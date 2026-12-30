"""Tests for component harmonization functions."""

import numpy as np
import pandas as pd
import pytest

from mpspline.spline import mpspline, mpspline_one, to_soilprofilecollection
from mpspline.utils import extract_numeric_properties


class TestHarmonizeComponent:
    """Test mpspline_one function with default (Long) output."""

    def test_simple_component_harmonization(self, simple_horizons):
        """Verify basic harmonization logic and metadata preservation."""
        component = {
            "cokey": 1234,
            "compname": "Test",
            "horizons": simple_horizons,
        }

        result = mpspline_one(component)

        assert isinstance(result, list)
        assert result[0]["cokey"] == 1234
        assert result[0]["compname"] == "Test"

        clay_records = [r for r in result if r["var_name"] == "clay"]
        assert len(clay_records) > 0
        assert all(k in clay_records[0] for k in ["upper", "lower", "value"])

    def test_miami_soil_harmonization(self, miami_soil):
        """Verify all standard properties are processed for Miami soil."""
        result = mpspline_one(miami_soil)
        found_vars = {r["var_name"] for r in result}
        expected_vars = {"clay", "sand", "silt", "om_r", "ph1to1h2o_r"}
        assert expected_vars.issubset(found_vars)

    def test_custom_target_depths(self, simple_horizons):
        """Verify harmonization to user-specified depth intervals."""
        component = {"cokey": 123, "horizons": simple_horizons}
        custom_depths = [(0, 10), (10, 30), (30, 50)]

        result = mpspline_one(component, target_depths=custom_depths)

        clay_records = [r for r in result if r["var_name"] == "clay"]
        assert len(clay_records) == 3
        assert clay_records[0]["upper"] == 0
        assert clay_records[0]["lower"] == 10

    def test_specific_properties(self, simple_horizons):
        """Verify filtering of properties to process."""
        component = {"cokey": 123, "horizons": simple_horizons}
        result = mpspline_one(component, var_name=["clay", "sand"])

        found_vars = {r["var_name"] for r in result}
        assert "clay" in found_vars
        assert "sand" in found_vars
        assert "silt" not in found_vars

    def test_invalid_horizons_handling(self):
        """Verify error handling for invalid horizon sequences."""
        component = {
            "cokey": 123,
            "horizons": [{"hzname": "Ap", "upper": 50, "lower": 20}],
        }

        with pytest.raises(ValueError):
            mpspline_one(component, strict=True)

        # Long format returns empty list on failure in non-strict mode
        assert mpspline_one(component, strict=False) == []

    def test_missing_property_handling(self):
        """Verify skipping of non-existent properties."""
        component = {
            "cokey": 123,
            "horizons": [
                {"hzname": "A", "upper": 0, "lower": 20, "clay": 25.0},
                {"hzname": "B", "upper": 20, "lower": 50, "clay": 35.0},
            ],
        }
        result = mpspline_one(component, var_name=["nonexistent", "clay"])
        found_vars = {r["var_name"] for r in result}
        assert "clay" in found_vars
        assert "nonexistent" not in found_vars

    def test_partial_property_data(self):
        """Verify interpolation when property is missing from some horizons."""
        component = {
            "cokey": 123,
            "horizons": [
                {"hzname": "A", "upper": 0, "lower": 20, "clay": 25.0},
                {"hzname": "B", "upper": 20, "lower": 50},
                {"hzname": "C", "upper": 50, "lower": 80, "clay": 28.0},
            ],
        }
        result = mpspline_one(component, strict=False)
        assert any(r["var_name"] == "clay" for r in result)


class TestWideFormat:
    """Test optional wide format output for backward compatibility."""

    def test_wide_output_format(self, simple_horizons):
        """Verify flat dictionary structure when requesting wide format."""
        component = {"cokey": 123, "horizons": simple_horizons}
        result = mpspline_one(component, output_type="wide")

        assert isinstance(result, dict)
        assert "clay_0_5" in result

    def test_mass_preservation_conceptual_wide(self, miami_soil):
        """Verify expected keys exist in wide output for multiple properties."""
        result = mpspline_one(miami_soil, output_type="wide")
        for prop in ["clay", "sand", "silt"]:
            assert any(k.startswith(f"{prop}_") for k in result.keys())


class TestHarmonizeComponentsBulk:
    """Test mpspline function for multiple profiles."""

    def test_bulk_multiple_components(self, multiple_components):
        """Verify long format DataFrame output for multiple profiles."""
        df = mpspline(multiple_components)
        assert isinstance(df, pd.DataFrame)
        assert len(df) > len(multiple_components)
        assert all(c in df.columns for c in ["var_name", "upper", "lower", "value"])

    def test_bulk_empty_list(self):
        """Verify empty list input returns empty DataFrame."""
        assert len(mpspline([])) == 0

    def test_bulk_single_component(self, miami_soil):
        """Verify list with single component returns populated DataFrame."""
        df = mpspline([miami_soil])
        assert len(df) > 0
        assert df.iloc[0]["cokey"] == miami_soil["cokey"]

    def test_bulk_output_structure(self, multiple_components):
        """Verify the structure of bulk output."""
        df = mpspline(multiple_components)
        # Verify output contains all processed profiles with expected structure
        assert len(df) > 0
        assert all(c in df.columns for c in ["var_name", "upper", "lower", "value"])
        # Each component has multiple depth intervals and properties
        expected_min_rows = len(multiple_components) * 2  # At least 2 rows per component
        assert len(df) >= expected_min_rows

    def test_bulk_wide_format(self, multiple_components):
        """Verify wide format DataFrame output."""
        df = mpspline(multiple_components, output_type="wide")
        assert len(df) == len(multiple_components)
        assert "clay_0_5" in df.columns


class TestErrorHandling:
    """Test error handling and edge cases."""

    def test_single_horizon_component(self):
        """Verify failure for components with fewer than 2 horizons."""
        component = {
            "cokey": 123,
            "horizons": [{"hzname": "A", "upper": 0, "lower": 20, "clay": 25.0}],
        }
        with pytest.raises(ValueError):
            mpspline_one(component, strict=True)
        assert mpspline_one(component, strict=False) == []

    def test_all_nan_property(self):
        """Verify handling of properties with entirely NaN values."""
        component = {
            "cokey": 123,
            "horizons": [
                {"hzname": "A", "upper": 0, "lower": 20, "clay": np.nan},
                {"hzname": "B", "upper": 20, "lower": 50, "clay": np.nan},
            ],
        }
        result = mpspline_one(component, strict=False)
        clay_recs = [r for r in result if r["var_name"] == "clay"]
        assert len(clay_recs) > 0
        assert all(np.isnan(r["value"]) for r in clay_recs)


class TestModes:
    """Test different output modes (dcm, 1cm, icm)."""

    def test_1cm_mode(self, simple_horizons):
        """Verify high-resolution 1cm output mode."""
        df = mpspline([{"cokey": 1, "horizons": simple_horizons}], mode="1cm")
        assert "depth" in df.columns

        # Count numeric properties dynamically using utility
        numeric_props = extract_numeric_properties(simple_horizons)
        prop_count = len(numeric_props)
        max_depth = int(round(max(h["lower"] for h in simple_horizons)))
        assert len(df) == (max_depth + 1) * prop_count

    def test_icm_mode(self, simple_horizons):
        """Verify smoothed input interval output mode."""
        df = mpspline([{"cokey": 1, "horizons": simple_horizons}], mode="icm")
        # 2 horizons * 4 properties = 8 records
        assert len(df) == 8


@pytest.mark.parametrize("top,bottom", [("top", "bottom"), ("hzdept_r", "hzdepb_r")])
def test_depth_name_aliases(top, bottom):
    """Depth aliases give the same result as upper/lower and are not harmonized themselves."""

    def profile(t, b):
        return {"horizons": [{t: 0, b: 20, "clay": 24.5}, {t: 20, b: 50, "clay": 35.2}]}

    expected = mpspline(profile("upper", "lower"), strict=True)
    assert expected
    assert str(mpspline(profile(top, bottom), strict=True)) == str(expected)


def test_overlapping_horizons(invalid_horizons_overlap):
    """Overlaps raise in strict mode; otherwise the profile is not harmonized."""
    profile = {"horizons": invalid_horizons_overlap}
    with pytest.raises(ValueError, match="Overlap detected"):
        mpspline(profile, strict=True)

    result = mpspline(profile)
    assert len(result) == 6
    assert all(np.isnan(r["value"]) for r in result)
    assert mpspline(profile, mode="1cm") == []
    assert mpspline(profile, mode="icm") == []


NAN = float("nan")


@pytest.mark.parametrize(
    "depths",
    [
        [(0, 30), (NAN, 10), (20, 50)],  # NaN horizon sorted between the overlapping ones
        [(NAN, 30), (20, 50)],  # first top is filled with 0
        [(0, 30), (20, NAN)],  # last bottom is filled
        [(0, 20, NAN), (NAN, 50), (30, 60)],  # filled only if the first horizon is ignored
    ],
)
def test_strict_overlap_with_nan_depths(depths):
    """Strict mode finds overlaps that depend on how missing depths and values are handled."""
    horizons = [{"upper": t, "lower": b, "clay": (c or [20.0])[0]} for t, b, *c in depths]
    with pytest.raises(ValueError, match="Overlap"):
        mpspline({"horizons": horizons}, strict=True)


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize(
    "depths",
    [
        [(0, 20), (NAN, 50)],  # one usable horizon
        [(0, NAN), (NAN, 50)],
        [(20, NAN), (NAN, 60)],  # none usable
    ],
)
def test_fewer_than_two_usable_horizons(depths, strict):
    """Values are not extended to other depths when too few horizons are usable."""
    horizons = [{"upper": t, "lower": b, "clay": 20.0} for t, b in depths]
    profile = {"horizons": horizons}
    result = mpspline(profile, strict=strict)
    assert len(result) == 6
    assert all(np.isnan(r["value"]) for r in result)
    assert mpspline(profile, mode="icm", strict=strict) == []


def test_unrecognized_depth_names():
    """The error names the missing fields; non-strict mode skips the profile."""
    profile = {
        "horizons": [{"start": 0, "end": 20, "clay": 1}, {"start": 20, "end": 50, "clay": 2}]
    }
    with pytest.raises(ValueError, match="missing fields: upper, lower"):
        mpspline(profile, strict=True)
    assert mpspline(profile) == []


class TestToSoilProfileCollection:
    """Test conversion of mpspline() output to SoilProfileCollection."""

    @pytest.fixture(autouse=True)
    def _require_spc(self):
        pytest.importorskip("soilprofilecollection")

    @staticmethod
    def profile(cokey, breaks=((0, 20), (20, 50)), ids=None):
        """Build a profile with clay and sand; ids are added to each horizon."""
        horizons = [
            {
                "upper": top,
                "lower": bottom,
                "clay": 20.0 + cokey + i,
                "sand": 50.0 - i,
                **(ids or {}),
            }
            for i, (top, bottom) in enumerate(breaks)
        ]
        return {"cokey": cokey, "compname": f"soil{cokey}", "horizons": horizons}

    @pytest.mark.parametrize("mode", ["dcm", "icm"])
    def test_values_and_site(self, mode):
        """Each interval becomes one row, with values under the right profile and property."""
        df = mpspline([self.profile(2), self.profile(1)], mode=mode)
        spc = to_soilprofilecollection(df)

        hz = spc.horizons
        assert len(hz) == len(df) / 2  # two properties
        assert spc.site.loc[2, "compname"] == "soil2"
        for row in df.dropna().itertuples():
            match = hz[(hz.cokey == row.cokey) & (hz.upper == row.upper) & (hz.lower == row.lower)]
            assert match[row.var_name].tolist() == [row.value]

    def test_single_profile(self):
        """A single profile's long output is a list of records."""
        spc = to_soilprofilecollection(mpspline(self.profile(1)))
        assert len(spc.horizons) == 6

    def test_ids_in_horizons(self):
        """Numeric IDs stored in horizons, as in SSURGO tables, are not treated as data."""
        df = mpspline([self.profile(k, ids={"cokey": k, "hzid": 7}) for k in (1, 2)])
        hz = to_soilprofilecollection(df).horizons
        assert set(hz["cokey"]) == {1, 2}
        assert hz["hzid"].is_unique

    def test_gap(self):
        """Gaps between horizons are kept."""
        df = mpspline([self.profile(1, breaks=((0, 20), (25, 50)))], mode="icm")
        assert to_soilprofilecollection(df).horizons["upper"].tolist() == [0, 25]

    @pytest.mark.parametrize(
        "profiles,kwargs,message",
        [
            (((1,),), {"output_type": "wide"}, "Missing columns"),
            (((1,),), {"mode": "1cm"}, "Missing columns"),
            (((1,), (1,)), {}, "unique for each profile"),
            (((1,), (1, ((0, 10), (10, 60)))), {"mode": "icm"}, "unique for each profile"),
            (((1,),), {"target_depths": [(0, 30), (20, 50)]}, "do not overlap"),
            (((1,),), {"target_depths": [(0, 5), (15, 5)]}, "inverted"),
            (((1, ((0, 20),)),), {}, "No harmonized results"),
        ],
    )
    def test_unusable_input(self, profiles, kwargs, message):
        """Input that cannot be converted faithfully is rejected."""
        df = mpspline([self.profile(*p) for p in profiles], **kwargs)
        with pytest.raises(ValueError, match=message):
            to_soilprofilecollection(df)

    def test_single_wide_profile(self):
        """A single profile's wide output is a dict, which has no depth columns."""
        with pytest.raises(ValueError, match="Missing columns"):
            to_soilprofilecollection(mpspline(self.profile(1), output_type="wide"))

    def test_only_ids(self):
        """Output with no properties other than IDs has nothing to convert."""
        df = mpspline([self.profile(1, ids={"cokey": 1})], var_name="cokey")
        with pytest.raises(ValueError, match="No harmonized results"):
            to_soilprofilecollection(df)

    def test_conflicting_metadata(self):
        """Profiles that share an ID but not metadata are not merged."""
        first = self.profile(1, breaks=((0, 10), (10, 20)))
        second = self.profile(1, breaks=((20, 30), (30, 40))) | {"compname": "other"}
        other = self.profile(2) | {"compname": ["a list"]}
        df = mpspline([first, second, other], mode="icm")
        with pytest.raises(ValueError, match="compname"):
            to_soilprofilecollection(df)

    def test_metadata_types(self):
        """List, NaN and arbitrary object metadata are kept."""
        profile = self.profile(1) | {"tags": ["x"], "slope": NAN, "source": object()}
        site = to_soilprofilecollection(mpspline([profile])).site.loc[1]
        assert site["tags"] == ["x"]
        assert np.isnan(site["slope"])
        assert type(site["source"]) is object

    def test_reserved_idcol(self):
        """The generated horizon ID column cannot be the profile ID."""
        df = mpspline([self.profile(1)]).rename(columns={"cokey": "hzid"})
        with pytest.raises(ValueError, match="idcol cannot be"):
            to_soilprofilecollection(df, idcol="hzid")

    def test_missing_id(self):
        """Every profile needs an identifier."""
        no_id = {"horizons": self.profile(1)["horizons"]}
        with pytest.raises(ValueError, match="cokey"):
            to_soilprofilecollection(mpspline([self.profile(1), no_id]))
