import json
import runpy
from collections import defaultdict

import pytest

from PyPoE.poe.file.specification.fields import VirtualField
from PyPoE.poe.file.specification.generation import import_dat_schema


def _column(name, type_, **kwargs):
    return {
        "name": name,
        "type": type_,
        "array": False,
        "interval": False,
        "references": None,
        "unique": False,
        "file": None,
        "files": None,
        "description": None,
        **kwargs,
    }


def _schema_json():
    common_columns = [
        _column("Id", "u32", unique=True),
        _column("Name", "string", description="Display name"),
        _column(
            "TargetKey",
            "foreignrow",
            references={"table": "Target", "column": "Id"},
        ),
        _column("ChanceValue", "f32", interval=True),
        _column(None, "i16"),
    ]
    tables = [
        {"name": "Common", "validFor": 3, "columns": common_columns},
        {"name": "Target", "validFor": 3, "columns": [_column("Id", "u32")]},
        {"name": "Poe1Only", "validFor": 1, "columns": [_column("Id", "u32")]},
        {"name": "Poe2Only", "validFor": 2, "columns": [_column("Id", "u32")]},
    ]
    return json.dumps({"tables": tables})


@pytest.mark.parametrize(
    ("sequel", "expected_tables"),
    [
        (1, {"Common.dat", "Target.dat", "Poe1Only.dat"}),
        (2, {"Common.dat", "Target.dat", "Poe2Only.dat"}),
    ],
)
def test_get_spec_matches_generated_module(monkeypatch, tmp_path, sequel, expected_tables):
    schema_json = _schema_json()
    monkeypatch.setattr(
        import_dat_schema,
        "_read_latest_dat_schema_release",
        lambda url: schema_json,
    )

    def adapt_to_spec(version, schema, virtual_fields):
        virtual_fields["Common"]["LegacyName"] = VirtualField("LegacyName", ("Name",), alias=True)

    monkeypatch.setattr(import_dat_schema, "_adapt_to_spec", adapt_to_spec)
    actual = import_dat_schema.get_spec(sequel, adapt_versions=("stable",))

    tables = import_dat_schema._load_dat_schema_tables(schema_json, sequel)
    virtual_fields = defaultdict(dict)
    adapt_to_spec(None, tables, virtual_fields)
    generated_module = tmp_path / "generated.py"
    generated_module.write_text(
        import_dat_schema._convert_tables(tables, virtual_fields, sequel), encoding="utf-8"
    )
    generated = runpy.run_path(str(generated_module))["specification"]

    assert actual.as_dict() == generated.as_dict()
    assert set(actual) == expected_tables
    assert actual.sequel == sequel
    assert actual["Common.dat"].fields["TargetKey"].key == "Target.dat"
    assert {"ChanceMin", "ChanceMax"}.issubset(actual["Common.dat"].fields)
    assert "GeneratedDoNotUse1" in actual["Common.dat"].fields
    assert actual["Common.dat"].virtual_fields["LegacyName"].fields == ("Name",)


def test_get_spec_with_empty_schema(monkeypatch):
    monkeypatch.setattr(
        import_dat_schema, "_read_latest_dat_schema_release", lambda url: '{"tables": []}'
    )

    result = import_dat_schema.get_spec(1)

    assert result.sequel == 1
    assert result == {}


def test_load_specification_rejects_executable_expression():
    with pytest.raises(ValueError, match="Unsupported expression"):
        import_dat_schema._load_specification("specification = __import__('os').system('true')")
