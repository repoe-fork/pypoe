"""
Tests for PyPoE.poe.file.dat

Overview
===============================================================================

+----------+------------------------------------------------------------------+
| Path     | tests/PyPoE/poe/file/test_dat.py                                 |
+----------+------------------------------------------------------------------+
| Version  | 1.0.0a0                                                          |
+----------+------------------------------------------------------------------+
| Revision | $Id$                  |
+----------+------------------------------------------------------------------+
| Author   | Omega_K2                                                         |
+----------+------------------------------------------------------------------+

Description
===============================================================================

Tests for dat.py

Agreement
===============================================================================

See PyPoE/LICENSE

TODO
===============================================================================

- more/better tests for DatFile
- RecordList tests
===============================================================================
"""

# =============================================================================
# Imports
# =============================================================================

# Python
import os
import struct
from types import SimpleNamespace

# 3rd Party
import pytest

# self
from PyPoE.poe import poe1constants as constants
from PyPoE.poe.file import dat
from PyPoE.poe.file.specification import load
from PyPoE.poe.file.specification.fields import Field, File, Specification, VirtualField

# =============================================================================
# Setup
# =============================================================================

spec_dir = os.path.join(os.path.split(os.path.realpath(__file__))[0], "_data", "specifications")

test_data = data = [
    ("bool", "?", 1),
    ("byte", "b", -(2**7) + 1),
    ("ubyte", "B", 2**8 - 2),
    ("short", "h", -(2**15) + 1),
    ("ushort", "H", 2**16 - 2),
    ("int", "i", -(2**31) + 1),
    ("uint", "I", 2**32 - 2),
    ("long", "q", -(2**63) + 1),
    ("ulong", "Q", 2**64 - 2),
]

test_str = "Hello world"
test_str_enc = test_str.encode("utf-16le") + b"\x00\x00\x00\x00"
test_list = [17418241, 777123, 0xFEFEFEFE]


@pytest.fixture(scope="module")
def testspec_dat_file():
    # One row
    temp_file = []
    baseptr = 8
    # One row
    temp_file.append(struct.pack("<I", 1))
    for item in test_data:
        temp_file.append(struct.pack("<" + item[1], item[2]))
    # ref|string -> int pointer
    temp_file.append(struct.pack("<i", baseptr))
    baseptr += len(test_str_enc)
    # ref|list -> int size, int pointer
    temp_file.append(struct.pack("<i", 3))
    temp_file.append(struct.pack("<i", baseptr))
    baseptr += 3 * 4
    # ref|ref|ref|int
    # The first reference in the data list
    temp_file.append(struct.pack("<i", baseptr))
    baseptr += 4

    # Magic number
    temp_file.append(dat.DAT_FILE_MAGIC_NUMBER)
    # Data
    temp_file.append(test_str_enc)
    for item in test_list:
        temp_file.append(struct.pack("<I", item))

    # ref|ref|ref|int
    # the two extra refs, and integer value
    for i in range(0, 2):
        temp_file.append(struct.pack("<i", baseptr))
        baseptr += 4
    temp_file.append(struct.pack("<i", 0x1337))
    baseptr += 4

    return b"".join(temp_file)


@pytest.fixture(scope="module")
def rr_temp_dir(tmpdir_factory):
    file_datas = (
        {
            "file_name": "Main.dat",
            "data": (
                (0, 1, 0, 0, 10, 1),
                (1, 2, 1, 1, 20, 2),
                (2, 3, 3, 0xFEFEFEFE, 30, 3),
            ),
        },
        {
            "file_name": "Other.dat",
            "data": (
                (10,),
                (20,),
                (30,),
            ),
        },
    )

    temp_dir = str(tmpdir_factory.mktemp("rrtest"))
    os.mkdir(os.path.join(temp_dir, "Data"))

    for file_data in file_datas:
        with open(os.path.join(temp_dir, "Data", file_data["file_name"]), "wb") as temp_file:
            temp_file.write(struct.pack("<I", len(file_data["data"])))
            for row in file_data["data"]:
                for value in row:
                    temp_file.write(struct.pack("<I", value))
            temp_file.write(dat.DAT_FILE_MAGIC_NUMBER)

    return temp_dir


@pytest.fixture(scope="module")
def rr_instance(rr_temp_dir):
    return dat.RelationalReader(
        path_or_file_system=rr_temp_dir,
        read_options={
            "specification": load(os.path.join(spec_dir, "rr_test.py")),
            "use_dat_value": False,
        },
    )


# =============================================================================
# Tests
# =============================================================================


def test_load():
    return load(os.path.join(spec_dir, "dat_testspec.py"))


#
# DatValue
#
# DatValue instances are created by the script, so they don't contain any
# error checking upon creation themselves.
# Hence we just test for them working correctly with correct information.


class TestDatRecord:
    @staticmethod
    def make_record(columns, values, virtual_fields=None):
        parent = SimpleNamespace(
            table_columns={name: {"index": index} for index, name in enumerate(columns)},
            specification={"virtual_fields": virtual_fields or {}},
            file_name="PassiveSkills.dat64",
        )
        record = dat.DatRecord(parent, 0)
        record.extend(values)
        return record

    @pytest.mark.parametrize(
        "column, requested_name",
        (
            ("PassiveSkillBuffs", "PassiveSkillBuffsKeys"),
            ("PassiveSkillBuffsKeys", "PassiveSkillBuffs"),
            ("BuffTemplates2", "BuffTemplatesKeys2"),
            ("BuffTemplatesKeys2", "BuffTemplates2"),
        ),
    )
    def test_common_alias_fallback(self, column, requested_name):
        record = self.make_record((column,), (42,))

        assert record[requested_name] == 42

    def test_exact_column_precedes_alias_fallback(self):
        record = self.make_record(
            ("PassiveSkillBuffs", "PassiveSkillBuffsKeys"),
            (42, 43),
        )

        assert record["PassiveSkillBuffsKeys"] == 43

    def test_exact_virtual_field_precedes_alias_fallback(self):
        record = self.make_record(
            ("PassiveSkillBuffs", "VirtualValue"),
            (42, 43),
            virtual_fields={
                "PassiveSkillBuffsKeys": {
                    "fields": ("VirtualValue",),
                    "zip": False,
                    "alias": False,
                }
            },
        )

        assert record["PassiveSkillBuffsKeys"] == [43]

    def test_common_alias_fallback_dereferences_dat_value(self):
        record = self.make_record(
            ("PassiveSkillBuffs",),
            (dat.DatValue(value=42),),
        )

        assert record["PassiveSkillBuffsKeys"] == 42

    def test_ambiguous_common_alias_raises_key_error(self):
        record = self.make_record(("SkillKey", "SkillKeys"), (42, 43))

        with pytest.raises(KeyError, match="No column Skill found in PassiveSkills.dat64"):
            record["Skill"]

    def test_virtual_fields_are_not_alias_fallback_targets(self):
        record = self.make_record(
            ("VirtualValue",),
            (42,),
            virtual_fields={
                "PassiveSkillBuffsKeys": {
                    "fields": ("VirtualValue",),
                    "zip": False,
                    "alias": False,
                }
            },
        )

        with pytest.raises(
            KeyError, match="No column PassiveSkillBuffs found in PassiveSkills.dat64"
        ):
            record["PassiveSkillBuffs"]

    def test_unknown_column_raises_key_error(self):
        record = self.make_record(("PassiveSkillBuffs",), (42,))

        with pytest.raises(KeyError, match="No column Unknown found in PassiveSkills.dat64"):
            record["Unknown"]


class TestDatReaderIndex:
    @staticmethod
    def make_reader(fields, virtual_fields=(), rows=()):
        specification = Specification(
            2,
            {
                "Test.dat": File(
                    fields=tuple(fields),
                    virtual_fields=tuple(virtual_fields),
                )
            },
        )
        reader = dat.DatReader("Test.dat", specification=specification)
        for rowid, values in enumerate(rows):
            record = dat.DatRecord(reader, rowid)
            record.extend(values)
            reader.table_data.append(record)
        return reader

    def test_build_index_resolves_buff_visuals_key(self):
        reader = self.make_reader(
            (Field(name="BuffVisuals", type="int"),),
            rows=((42,),),
        )

        reader.build_index("BuffVisualsKey")

        assert reader.index["BuffVisualsKey"][42].only() == reader[0]

    def test_build_index_resolves_reverse_numbered_alias(self):
        reader = self.make_reader(
            (Field(name="BuffTemplatesKeys2", type="int"),),
            rows=((42,),),
        )

        reader.build_index("BuffTemplates2")

        assert reader.index["BuffTemplates2"][42].only() == reader[0]

    def test_build_index_resolves_list_alias(self):
        reader = self.make_reader(
            (Field(name="PassiveSkillBuffs", type="ref|list|int"),),
            rows=(([1, 2],),),
        )

        reader.build_index("PassiveSkillBuffsKeys")

        assert reader.index["PassiveSkillBuffsKeys"][1].only() == reader[0]
        assert reader.index["PassiveSkillBuffsKeys"][2].only() == reader[0]

    def test_build_index_deduplicates_and_exposes_requested_names(self):
        reader = self.make_reader(
            (Field(name="BuffVisuals", type="int"),),
            rows=((42,),),
        )

        reader.build_index((name for name in ("BuffVisualsKey", "BuffVisuals", "BuffVisualsKey")))

        assert reader.index["BuffVisualsKey"] is reader.index["BuffVisuals"]
        assert reader.index["BuffVisualsKey"][42].only() == reader[0]

    def test_build_index_rebuild_updates_previously_exposed_aliases(self):
        reader = self.make_reader(
            (Field(name="BuffVisuals", type="int"),),
            rows=((42,),),
        )
        reader.build_index("BuffVisualsKey")
        old_index = reader.index["BuffVisualsKey"]

        reader.build_index("BuffVisuals")

        assert reader.index["BuffVisualsKey"] is reader.index["BuffVisuals"]
        assert reader.index["BuffVisualsKey"] is not old_index
        assert reader.index["BuffVisualsKey"][42].only() == reader[0]

    def test_exact_column_precedes_common_alias(self):
        reader = self.make_reader(
            (
                Field(name="BuffVisuals", type="int"),
                Field(name="BuffVisualsKey", type="int"),
            ),
            rows=((41, 42),),
        )

        reader.build_index("BuffVisualsKey")

        assert reader.index["BuffVisualsKey"].column == "BuffVisualsKey"
        assert reader.index["BuffVisualsKey"][42].only() == reader[0]

    def test_explicit_virtual_alias_precedes_common_alias(self):
        reader = self.make_reader(
            (
                Field(name="BuffVisuals", type="int"),
                Field(name="Target", type="int"),
            ),
            virtual_fields=(VirtualField(name="BuffVisualsKey", fields=("Target",), alias=True),),
            rows=((41, 42),),
        )

        reader.build_index("BuffVisualsKey")

        assert reader.index["BuffVisualsKey"].column == "Target"
        assert reader.index["BuffVisualsKey"][42].only() == reader[0]

    def test_automatic_index_preserves_unique_virtual_alias(self):
        reader = self.make_reader(
            (Field(name="Id", type="int", unique=True),),
            virtual_fields=(VirtualField(name="IdAlias", fields=("Id",), alias=True),),
            rows=((42,),),
        )

        reader.build_index()

        assert reader.index["IdAlias"] is reader.index["Id"]
        assert reader.index["Id"][42].only() == reader[0]

    @pytest.mark.parametrize(
        "columns, requested_name",
        (
            (("SkillKey", "SkillKeys"), "Skill"),
            (("BuffVisuals",), "Unknown"),
        ),
    )
    def test_ambiguous_or_unknown_index_name_raises_for_empty_table(self, columns, requested_name):
        reader = self.make_reader(
            tuple(Field(name=name, type="int") for name in columns),
        )

        with pytest.raises(KeyError):
            reader.build_index(requested_name)

    def test_non_alias_virtual_field_is_not_indexable(self):
        reader = self.make_reader(
            (Field(name="Target", type="int"),),
            virtual_fields=(VirtualField(name="Combined", fields=("Target",)),),
            rows=((42,),),
        )

        with pytest.raises(KeyError):
            reader.build_index("Combined")


class TestDatValue:
    # Basic Data
    dv_basic = dat.DatValue(value=5, offset=0, size=4, parent=None, specification=None)
    dv_basic_int_negative = dat.DatValue(
        value=-42, offset=0, size=4, parent=None, specification=None
    )
    dv_basic_int_positive = dat.DatValue(
        value=1337, offset=0, size=4, parent=None, specification=None
    )
    dv_basic_str_test = dat.DatValue(
        value="test", offset=0, size=4 * 2 + 4, parent=None, specification=None
    )
    dv_basic_str_a = dat.DatValue(
        value="a", offset=0, size=1 * 2 + 4, parent=None, specification=None
    )
    dv_basic_str_z = dat.DatValue(
        value="z", offset=0, size=1 * 2 + 4, parent=None, specification=None
    )

    # Raw
    dv_raw = dat.DatValue(value=b"\x00\x00", offset=0, size=2, parent=None, specification=None)

    # Pointers
    dv_pointer = dat.DatValue(value=8, offset=0, size=4, parent=None, specification=None)
    dv_pointer.child = dat.DatValue(
        value="test", offset=8, size=4 * 2 + 4, parent=dv_pointer, specification=None
    )

    dv_pointer_int_negative = dat.DatValue(
        value=8, offset=0, size=4, parent=None, specification=None
    )
    dv_pointer_int_negative.child = dat.DatValue(
        value=-42, offset=8, size=4, parent=dv_pointer_int_negative, specification=None
    )

    dv_pointer_int_positive = dat.DatValue(
        value=8, offset=0, size=4, parent=None, specification=None
    )
    dv_pointer_int_positive.child = dat.DatValue(
        value=1337, offset=8, size=4, parent=dv_pointer_int_positive, specification=None
    )

    # Lists
    dv_list = dat.DatValue(value=(3, 8), offset=0, size=8, parent=None, specification=None)
    dv_list.children = [
        dat.DatValue(value=1, offset=8, size=4, parent=dv_list, specification=None),
        dat.DatValue(value=2, offset=12, size=4, parent=dv_list, specification=None),
        dat.DatValue(value=3, offset=16, size=4, parent=dv_list, specification=None),
    ]

    dv_list_reversed = dat.DatValue(value=(3, 8), offset=0, size=8, parent=None, specification=None)
    dv_list_reversed.children = [
        dat.DatValue(value=3, offset=8, size=4, parent=dv_list_reversed, specification=None),
        dat.DatValue(value=2, offset=12, size=4, parent=dv_list_reversed, specification=None),
        dat.DatValue(value=1, offset=16, size=4, parent=dv_list_reversed, specification=None),
    ]

    def test_instance_basic(self):
        """
        Test for a basic DatValue instance.
        """
        # Function tests
        assert self.dv_basic.get_value() == 5, "Value should be identical"

        # Property Tests
        with pytest.raises(TypeError):
            self.dv_basic.data_size
            self.dv_basic.data_start_offset
            self.dv_basic.data_end_offset
        assert self.dv_basic.is_data is False, "Should not be data"
        assert self.dv_basic.has_data is False, "Should not have any data"
        assert self.dv_basic.is_pointer is False, "Should not be a pointer"
        assert self.dv_basic.is_list is False, "Should not be a list"
        assert self.dv_basic.is_parsed is True, "Should count as parsed value"

    def test_instance_raw(self):
        """
        Test for a basic DatValue instance with raw data.
        """
        # Function tests
        assert self.dv_raw.get_value() == b"\x00\x00", "Value should be identical"

        # Property Tests
        with pytest.raises(TypeError):
            self.dv_raw.data_size
            self.dv_raw.data_start_offset
            self.dv_raw.data_end_offset
        assert self.dv_raw.is_data is False, "Should not be data"
        assert self.dv_raw.has_data is False, "Should not have any data"
        assert self.dv_raw.is_pointer is False, "Should not be a pointer"
        assert self.dv_raw.is_list is False, "Should not be a list"
        assert self.dv_raw.is_parsed is False, "Should count as unparsed/binary value"

    def test_instance_pointer(self):
        """
        Test for a pointer DatValue instance.
        """
        # Function tests
        assert self.dv_pointer.get_value() == "test", "Value should be identical"

        # Property Tests
        assert (
            self.dv_pointer.data_size == self.dv_pointer.child.size
        ), "Should return the size of the child"
        assert (
            self.dv_pointer.data_start_offset == self.dv_pointer.value
        ), "Should return the self.dv_pointer.value, i.e. the pointer"
        assert (
            self.dv_pointer.data_end_offset == self.dv_pointer.value + self.dv_pointer.data_size
        ), "Should be the pointer + sizeof(child)"
        assert self.dv_pointer.is_data is False, "Should not be data"
        assert self.dv_pointer.has_data is True, "Should have data"
        assert self.dv_pointer.is_pointer is True, "Should be a pointer"
        assert self.dv_pointer.is_list is False, "Should not be a list"
        assert self.dv_pointer.is_parsed is True, "Should count as parsed value"

        # Child Property tests
        with pytest.raises(TypeError):
            self.dv_pointer.child.data_size
            self.dv_pointer.child.data_start_offset
            self.dv_pointer.child.data_end_offset
        assert self.dv_pointer.child.is_data is True, "Should be data"
        assert self.dv_pointer.child.has_data is False, "Should not have any data"
        assert self.dv_pointer.child.is_pointer is False, "Should not be a pointer"
        assert self.dv_pointer.child.is_list is False, "Should not be a list"
        assert self.dv_pointer.child.is_parsed is True, "Should count as parsed value"

    def test_instance_list(self):
        """
        Test for a list DatValue instance.
        """
        # Function tests
        assert self.dv_list.get_value() == [1, 2, 3], "Value should be identical"

        # Property Tests
        assert (
            self.dv_list.data_size == self.dv_list.value[0] * self.dv_list.children[0].size
        ), "Should return sizeof(self) + sizeof(child)"
        assert (
            self.dv_list.data_start_offset == self.dv_list.value[1]
        ), "Should return the self.dv_list.value, i.e. the pointer"
        assert (
            self.dv_list.data_end_offset == self.dv_list.value[1] + self.dv_list.data_size
        ), "Should be the pointer + sizeof(child)"
        assert self.dv_list.is_data is False, "Should not be data"
        assert self.dv_list.has_data is True, "Should have data"
        assert self.dv_list.is_pointer is False, "Should not be a pointer"
        assert self.dv_list.is_list is True, "Should be a list"
        assert self.dv_list.is_parsed is True, "Should count as parsed value"

        # Child property tests
        for i in range(0, len(self.dv_list.children)):
            child = self.dv_list.children[i]
            with pytest.raises(TypeError):
                child.data_size
                child.data_start_offset
                child.data_end_offset
            assert child.is_data is True, "Should be data"
            assert child.has_data is False, "Should not have any data"
            assert child.is_pointer is False, "Should not be a pointer"
            assert child.is_list is False, "Should not be a list"
            assert child.is_parsed is True, "Should count as parsed value"

    # comprehensions are performed on the values, not the datvalues themselves

    types = ["__lt__", "__le__", "__eq__", "__ne__", "__gt__", "__ge__"]
    cmp_tests = []

    # Basic Tests
    basic_tests = [
        [dv_basic_int_negative, dv_basic],
        [dv_basic, dv_basic_int_positive],
        [dv_basic_int_negative, 0],
        [dv_basic_int_negative, dv_pointer_int_positive],
        [dv_basic_str_a, dv_basic_str_z],
        [dv_basic_str_a, "test"],
        [dv_basic_str_a, dv_pointer],
        [dv_list, dv_list_reversed],
        [dv_list, [8]],
    ]
    for item in zip(types, [True, True, False, True, False, False]):
        item = list(item)
        for vars in basic_tests:
            cmp_tests.append(item + vars)

    @pytest.mark.parametrize("cmp_type,result,a,b", cmp_tests)
    def test_cmp(self, cmp_type, result, a, b):
        assert getattr(a, cmp_type)(b) == result, "%s for %s and %s should return %s" % (
            cmp_type,
            a,
            b,
            result,
        )


#
# DatFile tests
#


def test_dat_file(testspec_dat_file):
    spec = test_load()

    df = dat.DatFile("TestSpec.dat", specification=spec)
    dr = df.read(testspec_dat_file)

    for row in dr:
        for test in test_data:
            assert row[test[0]] == test[2], "Value mismatch - int"
        assert row["ref|string"] == test_str, "Value mismatch - string"
        listref = row["ref|list|int"]
        assert listref[0] == test_list[0], "Value mismatch - list"
        assert listref[1] == test_list[1], "Value mismatch - list"
        # 0xFEFEFEFE is a magic key, so return -1
        assert listref[2] is None, "Value mismatch - list, special value"
        assert row["ref|ref|ref|int"] == 0x1337, "Value mismatch - nested pointers"


class TestSpecificationErrors:
    errors = (
        (
            "invalid_foreign_key_file.py",
            dat.SpecificationError.ERRORS.INVALID_FOREIGN_KEY_FILE,
        ),
        (
            "invalid_foreign_key_id.py",
            dat.SpecificationError.ERRORS.INVALID_FOREIGN_KEY_ID,
        ),
        (
            "invalid_argument_combination.py",
            dat.SpecificationError.ERRORS.INVALID_ARGUMENT_COMBINATION,
        ),
        (
            "invalid_enum_name.py",
            dat.SpecificationError.ERRORS.INVALID_ENUM_NAME,
        ),
        (
            "virtual_key_empty.py",
            dat.SpecificationError.ERRORS.VIRTUAL_KEY_EMPTY,
        ),
        (
            "virtual_key_duplicate.py",
            dat.SpecificationError.ERRORS.VIRTUAL_KEY_DUPLICATE,
        ),
        (
            "virtual_key_invalid_key.py",
            dat.SpecificationError.ERRORS.VIRTUAL_KEY_INVALID_KEY,
        ),
        (
            "virtual_key_invalid_data_type.py",
            dat.SpecificationError.ERRORS.VIRTUAL_KEY_INVALID_DATA_TYPE,
        ),
    )

    @pytest.mark.parametrize("file_name,error", errors)
    def test_validation_errors(self, file_name, error):
        with pytest.raises(dat.SpecificationError) as e:
            load(os.path.join(spec_dir, file_name))
        assert e.value.code == error

    def test_runtime_missing_specification(self, testspec_dat_file):
        df = dat.DatFile("TestSpec.dat")
        with pytest.raises(dat.SpecificationError) as e:
            df.read(testspec_dat_file)
        assert e.value.code == dat.SpecificationError.ERRORS.RUNTIME_MISSING_SPECIFICATION

    def test_runtime_rowsize_mismatch(self, rr_temp_dir):
        spec = load(os.path.join(spec_dir, "runtime_rowsize_mismatch.py"))
        df = dat.DatFile("Main.dat", specification=spec)
        with pytest.raises(dat.SpecificationError) as e:
            df.read(os.path.join(rr_temp_dir, "Data", "Main.dat"), specification=spec)

        assert e.value.code == dat.SpecificationError.ERRORS.RUNTIME_ROWSIZE_MISMATCH

    foreign_key_errors = (
        "runtime_missing_foreign_key1.py",
        "runtime_missing_foreign_key2.py",
    )

    @pytest.mark.parametrize("spec_name", foreign_key_errors)
    def test_runtime_missing_foreign_key(self, rr_temp_dir, spec_name):
        rr = dat.RelationalReader(
            path_or_file_system=rr_temp_dir,
            raise_error_on_missing_relation=True,
            read_options={
                "specification": load(os.path.join(spec_dir, spec_name)),
                "use_dat_value": False,
            },
        )
        with pytest.raises(dat.SpecificationError) as e:
            rr.get_file("Data/Main.dat")
        assert e.value.code == dat.SpecificationError.ERRORS.RUNTIME_MISSING_FOREIGN_KEY


class TestRelationalReader:
    relations_expected = {
        "ForeignKey": [0, 1, 2],
        "ForeignKeyOffset": [0, 1, 2],
        "ForeignKeyNone": [0, 1, None],
        "ForeignKeyCellValue": [0, 1, 2],
    }

    @pytest.mark.parametrize("use_dat_value", (True, False))
    def test_relations(self, rr_temp_dir, use_dat_value):
        rr = dat.RelationalReader(
            path_or_file_system=rr_temp_dir,
            read_options={
                "specification": load(os.path.join(spec_dir, "rr_test.py")),
                "use_dat_value": use_dat_value,
            },
        )

        for column, values in self.relations_expected.items():
            for i, row in enumerate(rr["Main.dat"]):
                expected = values[i]
                if expected is not None:
                    expected = rr["Other.dat"][expected]
                else:
                    expected = None

                assert row[column] == expected, "Testing against expected row"

    enums_expected = {
        "ConstTest": (constants.MOD_DOMAIN(1), constants.MOD_DOMAIN(2), constants.MOD_DOMAIN(3)),
    }

    @pytest.mark.parametrize("use_dat_value", (True, False))
    def test_enums(self, rr_temp_dir, use_dat_value):
        rr = dat.RelationalReader(
            path_or_file_system=rr_temp_dir,
            read_options={
                "specification": load(os.path.join(spec_dir, "rr_test.py")),
                "use_dat_value": use_dat_value,
            },
        )
        for column, values in self.enums_expected.items():
            for i, row in enumerate(rr["Main.dat"]):
                assert row[column] == values[i], "Testing against expected enum"

    def test_getitem(self, rr_instance):
        assert rr_instance["Main.dat"] == rr_instance.get_file("Data/Main.dat").reader
