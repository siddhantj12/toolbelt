from collections import namedtuple

import pytest

from toolbelt.mapping import (
    deep_merge,
    flatten_dict,
    get_path,
    invert,
    omit,
    pick,
    set_path,
    unflatten_dict,
)


class TestDeepMerge:
    def test_merges_nested_dicts_recursively(self):
        a = {"a": 1, "opts": {"x": 1, "y": 2}}
        b = {"opts": {"y": 3, "z": 4}}
        assert deep_merge(a, b) == {"a": 1, "opts": {"x": 1, "y": 3, "z": 4}}

    def test_non_dict_conflict_takes_b_outright(self):
        assert deep_merge({"x": {"y": 1}}, {"x": 5}) == {"x": 5}

    def test_does_not_mutate_inputs(self):
        a = {"opts": {"x": 1}}
        b = {"opts": {"y": 2}}
        deep_merge(a, b)
        assert a == {"opts": {"x": 1}}
        assert b == {"opts": {"y": 2}}

    def test_empty_inputs_yield_a_copy_of_the_other(self):
        assert deep_merge({}, {}) == {}
        assert deep_merge({"a": 1}, {}) == {"a": 1}
        assert deep_merge({}, {"a": 1}) == {"a": 1}

    def test_non_dict_argument_raises(self):
        with pytest.raises(TypeError):
            deep_merge({"a": 1}, None)

    def test_mutating_result_does_not_affect_a_key_only_a_had(self):
        a = {"untouched": {"z": 1}}
        merged = deep_merge(a, {})
        merged["untouched"]["z"] = 999
        assert a == {"untouched": {"z": 1}}

    def test_mutating_result_does_not_affect_a_key_only_b_had(self):
        b = {"untouched": {"z": 1}}
        merged = deep_merge({}, b)
        merged["untouched"]["z"] = 999
        assert b == {"untouched": {"z": 1}}

    def test_mutating_a_recursively_merged_nested_dict_does_not_affect_inputs(self):
        a = {"opts": {"x": 1, "y": 2}}
        b = {"opts": {"y": 3, "z": 4}}
        merged = deep_merge(a, b)
        merged["opts"]["x"] = 999
        assert a == {"opts": {"x": 1, "y": 2}}
        assert b == {"opts": {"y": 3, "z": 4}}


class TestGetPath:
    def test_looks_up_nested_value(self):
        assert get_path({"a": {"b": {"c": 1}}}, "a.b.c") == 1

    def test_single_segment_path(self):
        assert get_path({"a": 1}, "a") == 1

    def test_missing_segment_returns_default(self):
        assert get_path({"a": {}}, "a.b.c", default="missing") == "missing"

    def test_missing_segment_defaults_to_none(self):
        assert get_path({"a": {}}, "a.b.c") is None

    def test_non_mapping_value_along_path_returns_default(self):
        assert get_path({"a": [1, 2, 3]}, "a.b", default="missing") == "missing"

    def test_empty_mapping_returns_default(self):
        assert get_path({}, "a.b.c", default="missing") == "missing"

    def test_non_mapping_argument_raises(self):
        with pytest.raises(TypeError):
            get_path(["a", "b"], "a.b")


class TestPick:
    def test_keeps_only_given_keys(self):
        assert pick({"a": 1, "b": 2, "c": 3}, ["a", "c"]) == {"a": 1, "c": 3}

    def test_ignores_unknown_keys(self):
        assert pick({"a": 1}, ["a", "z"]) == {"a": 1}

    def test_empty_keys_returns_empty_dict(self):
        assert pick({"a": 1, "b": 2}, []) == {}

    def test_empty_mapping_returns_empty_dict(self):
        assert pick({}, ["a"]) == {}

    def test_does_not_mutate_input(self):
        original = {"a": 1, "b": 2}
        pick(original, ["a"])
        assert original == {"a": 1, "b": 2}

    def test_non_mapping_argument_raises(self):
        with pytest.raises(TypeError):
            pick(["a", "b"], ["a"])


class TestOmit:
    def test_drops_given_keys(self):
        assert omit({"a": 1, "b": 2, "c": 3}, ["b"]) == {"a": 1, "c": 3}

    def test_ignores_unknown_keys(self):
        assert omit({"a": 1}, ["z"]) == {"a": 1}

    def test_empty_keys_returns_full_copy(self):
        assert omit({"a": 1, "b": 2}, []) == {"a": 1, "b": 2}

    def test_empty_mapping_returns_empty_dict(self):
        assert omit({}, ["a"]) == {}

    def test_does_not_mutate_input(self):
        original = {"a": 1, "b": 2}
        omit(original, ["a"])
        assert original == {"a": 1, "b": 2}

    def test_non_mapping_argument_raises(self):
        with pytest.raises(TypeError):
            omit(["a", "b"], ["a"])


class TestFlattenDict:
    def test_flattens_nested_mappings_with_dotted_keys(self):
        nested = {"a": 1, "b": {"c": 2, "d": {"e": 3}}}
        assert flatten_dict(nested) == {"a": 1, "b.c": 2, "b.d.e": 3}

    def test_custom_separator(self):
        assert flatten_dict({"a": {"b": 1}}, sep="/") == {"a/b": 1}

    def test_empty_mapping_returns_empty_dict(self):
        assert flatten_dict({}) == {}

    def test_empty_nested_mapping_contributes_no_key(self):
        assert flatten_dict({"a": {}, "b": 1}) == {"b": 1}

    def test_later_colliding_key_wins(self):
        assert flatten_dict({"a.b": 1, "a": {"b": 2}}) == {"a.b": 2}

    def test_does_not_mutate_input(self):
        original = {"a": {"b": 1}}
        flatten_dict(original)
        assert original == {"a": {"b": 1}}

    def test_non_mapping_argument_raises(self):
        with pytest.raises(TypeError):
            flatten_dict(["a", "b"])


class TestUnflattenDict:
    def test_expands_dotted_keys_into_nested_mappings(self):
        flat = {"a": 1, "b.c": 2, "b.d.e": 3}
        assert unflatten_dict(flat) == {"a": 1, "b": {"c": 2, "d": {"e": 3}}}

    def test_custom_separator(self):
        assert unflatten_dict({"a/b": 1}, sep="/") == {"a": {"b": 1}}

    def test_empty_mapping_returns_empty_dict(self):
        assert unflatten_dict({}) == {}

    def test_is_the_inverse_of_flatten_dict(self):
        nested = {"a": 1, "b": {"c": 2, "d": {"e": 3}}}
        assert unflatten_dict(flatten_dict(nested)) == nested

    def test_key_colliding_with_another_keys_path_raises(self):
        with pytest.raises(ValueError):
            unflatten_dict({"a": 1, "a.b": 2})

    def test_non_mapping_argument_raises(self):
        with pytest.raises(TypeError):
            unflatten_dict(["a", "b"])


class TestInvert:
    def test_swaps_keys_and_values(self):
        assert invert({"a": 1, "b": 2}) == {1: "a", 2: "b"}

    def test_colliding_values_keep_the_last_key(self):
        assert invert({"a": 1, "b": 1}) == {1: "b"}

    def test_empty_input_returns_empty_dict(self):
        assert invert({}) == {}

    def test_does_not_mutate_input(self):
        original = {"a": 1, "b": 2}
        invert(original)
        assert original == {"a": 1, "b": 2}

    def test_non_mapping_argument_raises(self):
        with pytest.raises(TypeError):
            invert([("a", 1), ("b", 2)])

    def test_unhashable_value_raises(self):
        with pytest.raises(TypeError):
            invert({"a": [1, 2]})


class TestSetPath:
    def test_sets_nested_value_creating_intermediates(self):
        assert set_path({"a": {"b": 1}}, "a.c.d", 2) == {"a": {"b": 1, "c": {"d": 2}}}

    def test_single_segment_path(self):
        assert set_path({"a": 1}, "b", 2) == {"a": 1, "b": 2}

    def test_overwrites_non_dict_value_along_path(self):
        assert set_path({"a": 1}, "a.b", 2) == {"a": {"b": 2}}

    def test_empty_mapping_builds_full_path(self):
        assert set_path({}, "a.b", 1) == {"a": {"b": 1}}

    def test_does_not_mutate_input_or_its_nested_dicts(self):
        original = {"a": {"b": 1}}
        set_path(original, "a.c", 2)
        assert original == {"a": {"b": 1}}

    def test_mutating_result_does_not_affect_a_sibling_dict_the_path_never_touched(self):
        original = {"a": {"untouched": {"z": 1}}}
        result = set_path(original, "a.b", 2)
        result["a"]["untouched"]["z"] = 999
        assert original == {"a": {"untouched": {"z": 1}}}

    def test_mutating_result_does_not_affect_a_dict_the_path_walked_through(self):
        original = {"a": {"b": 1}}
        result = set_path(original, "a.c", 2)
        result["a"]["b"] = 999
        assert original == {"a": {"b": 1}}

    def test_mutating_result_does_not_affect_a_dict_nested_in_a_list(self):
        original = {"a": [{"z": 1}]}
        result = set_path(original, "b", 2)
        result["a"][0]["z"] = 999
        assert original == {"a": [{"z": 1}]}

    def test_mutating_result_does_not_affect_a_dict_nested_in_a_tuple(self):
        original = {"a": ({"z": 1},)}
        result = set_path(original, "b", 2)
        result["a"][0]["z"] = 999
        assert original == {"a": ({"z": 1},)}

    def test_namedtuple_nested_in_a_list_does_not_crash(self):
        Point = namedtuple("Point", ["x", "y"])
        original = {"a": [Point(1, 2)]}
        assert set_path(original, "b", 99) == {"a": [Point(1, 2)], "b": 99}

    def test_namedtuple_nested_in_an_untouched_dict_does_not_crash(self):
        Point = namedtuple("Point", ["x", "y"])
        original = {"a": {"p": Point(1, 2)}}
        assert set_path(original, "b", 99) == {"a": {"p": Point(1, 2)}, "b": 99}

    def test_non_mapping_argument_raises(self):
        with pytest.raises(TypeError):
            set_path(["a", "b"], "a.b", 1)

    def test_empty_path_raises(self):
        with pytest.raises(ValueError):
            set_path({"a": 1}, "", 1)
