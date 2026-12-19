"""Creation-point tests for the typing tiers (language-architecture.md).

Every ``parse_*``/``make_*`` function is the single owner of its rule;
these tests pin the accept/reject contract of each one.
"""

from __future__ import annotations

import math

import pytest

from genestudio.types import (
    make_account_id,
    make_analysis_id,
    make_project_id,
    make_sequence_id,
    parse_account_name,
    parse_account_status,
    parse_analysis_status,
    parse_analysis_type,
    parse_display_name,
    parse_entity_count,
    parse_error_message,
    parse_execution_seconds,
    parse_export_format,
    parse_export_kind,
    parse_file_path,
    parse_gc_percentage,
    parse_non_empty_string,
    parse_non_negative_float,
    parse_non_negative_int,
    parse_password_hash,
    parse_percentage,
    parse_positive_int,
    parse_project_description,
    parse_project_name,
    parse_project_status,
    parse_project_type,
    parse_report_format,
    parse_search_pattern,
    parse_search_query,
    parse_sequence_header,
    parse_sequence_length,
    parse_sequence_notes,
    parse_sequence_tag,
    parse_sequence_type,
    parse_validated_sequence,
    validate_sequence_alphabet,
)


class TestIdentityBrands:
    @pytest.mark.parametrize("make_id", [make_account_id, make_sequence_id,
                                         make_project_id, make_analysis_id])
    def test_ids_reject_non_positive(self, make_id):
        with pytest.raises(ValueError):
            make_id(0)
        with pytest.raises(ValueError):
            make_id(-3)

    @pytest.mark.parametrize("make_id", [make_account_id, make_sequence_id,
                                         make_project_id, make_analysis_id])
    def test_ids_accept_positive(self, make_id):
        assert make_id(1) == 1
        assert make_id(42) == 42


class TestStringPrimitives:
    def test_non_empty_rejects_blank(self):
        for raw in ("", "   ", "\t\n"):
            with pytest.raises(ValueError):
                parse_non_empty_string(raw)

    def test_non_empty_accepts_text(self):
        assert parse_non_empty_string("  x  ") == "  x  "


class TestNumberPrimitives:
    @pytest.mark.parametrize("bad", [0, -1, -100])
    def test_positive_int_rejects(self, bad):
        with pytest.raises(ValueError):
            parse_positive_int(bad)

    def test_positive_int_rejects_bool(self):
        with pytest.raises(ValueError):
            parse_positive_int(True)  # type: ignore[arg-type]

    def test_positive_int_accepts(self):
        assert parse_positive_int(7) == 7

    def test_non_negative_int(self):
        assert parse_non_negative_int(0) == 0
        with pytest.raises(ValueError):
            parse_non_negative_int(-1)

    @pytest.mark.parametrize("bad", [-0.1, 100.1, math.nan, math.inf, -math.inf])
    def test_percentage_rejects_out_of_range_and_non_finite(self, bad):
        with pytest.raises(ValueError):
            parse_percentage(bad)

    @pytest.mark.parametrize("good", [0.0, 50.0, 100.0])
    def test_percentage_accepts_range(self, good):
        assert parse_percentage(good) == good

    @pytest.mark.parametrize("bad", [-0.5, math.nan, math.inf])
    def test_non_negative_float_rejects(self, bad):
        with pytest.raises(ValueError):
            parse_non_negative_float(bad)

    def test_non_negative_float_accepts(self):
        assert parse_non_negative_float(0.0) == 0.0
        assert parse_non_negative_float(3.14) == 3.14


class TestAccountBrands:
    def test_account_name_strips_and_bounds(self):
        assert parse_account_name("  alice  ") == "alice"
        with pytest.raises(ValueError):
            parse_account_name("   ")
        with pytest.raises(ValueError):
            parse_account_name("x" * 65)

    def test_account_status_closed_set(self):
        assert parse_account_status("active") == "active"
        assert parse_account_status(" DISABLED ") == "disabled"
        with pytest.raises(ValueError):
            parse_account_status("banned")

    def test_password_hash_requires_material(self):
        with pytest.raises(ValueError):
            parse_password_hash("")
        assert parse_password_hash("$argon2id$hash") == "$argon2id$hash"

    def test_display_name_is_free_text(self):
        assert parse_display_name("") == ""
        assert parse_display_name("Dr. Smith") == "Dr. Smith"

    def test_entity_count_and_error_message(self):
        assert parse_entity_count(0) == 0
        with pytest.raises(ValueError):
            parse_entity_count(-1)
        with pytest.raises(ValueError):
            parse_error_message("")
        assert parse_error_message("boom") == "boom"


class TestProjectBrands:
    def test_project_name_required_and_bounded(self):
        with pytest.raises(ValueError):
            parse_project_name("  ")
        with pytest.raises(ValueError):
            parse_project_name("x" * 256)
        assert parse_project_name("My Project") == "My Project"

    def test_project_type_closed_set(self):
        assert parse_project_type("genome_assembly") == "genome_assembly"
        with pytest.raises(ValueError):
            parse_project_type("metagenomics")

    def test_project_status_closed_set(self):
        assert parse_project_status("archived") == "archived"
        with pytest.raises(ValueError):
            parse_project_status("deleted")

    def test_project_description_free_text(self):
        assert parse_project_description("") == ""
        assert parse_project_description("notes") == "notes"


class TestSequenceBrands:
    def test_header_required_and_bounded(self):
        with pytest.raises(ValueError):
            parse_sequence_header("")
        with pytest.raises(ValueError):
            parse_sequence_header("h" * 501)
        assert parse_sequence_header("seq1") == "seq1"

    def test_sequence_type_closed_set(self):
        assert parse_sequence_type("DNA") == "dna"
        assert parse_sequence_type(" protein ") == "protein"
        with pytest.raises(ValueError):
            parse_sequence_type("mrna")

    def test_length_and_gc(self):
        assert parse_sequence_length(0) == 0
        with pytest.raises(ValueError):
            parse_sequence_length(-1)
        assert parse_gc_percentage(0.0) == 0.0
        assert parse_gc_percentage(100.0) == 100.0
        with pytest.raises(ValueError):
            parse_gc_percentage(100.5)
        with pytest.raises(ValueError):
            parse_gc_percentage(-1.0)

    def test_notes_and_tag(self):
        assert parse_sequence_notes("") == ""
        assert parse_sequence_notes("any text") == "any text"
        with pytest.raises(ValueError):
            parse_sequence_tag("")
        assert parse_sequence_tag("important") == "important"

    @pytest.mark.parametrize("bad_char_seq", ["ACGT-", "ACGTU", "ACGT!"])
    def test_validated_sequence_rejects_bad_alphabet(self, bad_char_seq):
        with pytest.raises(ValueError):
            parse_validated_sequence(bad_char_seq, "dna")

    @pytest.mark.parametrize("seq_type,seq", [
        ("dna", "ACGTNacgtn"),
        ("rna", "ACGUNacgun"),
        ("protein", "ACDEFGHIKLMNPQRSTVWYX*"),
    ])
    def test_validated_sequence_accepts_iupac(self, seq_type, seq):
        assert parse_validated_sequence(seq, seq_type) == seq

    def test_empty_sequence_content_passes(self):
        assert parse_validated_sequence("", "dna") == ""

    def test_alphabet_rule_is_case_insensitive(self):
        validate_sequence_alphabet("acgtn", "dna")  # must not raise
        with pytest.raises(ValueError):
            validate_sequence_alphabet("ACGZ", "dna")


class TestAnalysisBrands:
    def test_analysis_type_closed_set(self):
        assert parse_analysis_type("gc_content") == "gc_content"
        with pytest.raises(ValueError):
            parse_analysis_type("blast")

    def test_analysis_status_closed_set(self):
        assert parse_analysis_status("running") == "running"
        with pytest.raises(ValueError):
            parse_analysis_status("queued")

    def test_execution_seconds(self):
        assert parse_execution_seconds(0.0) == 0.0
        assert parse_execution_seconds(1.5) == 1.5
        with pytest.raises(ValueError):
            parse_execution_seconds(-0.1)
        with pytest.raises(ValueError):
            parse_execution_seconds(math.nan)


class TestFileAndSearchBrands:
    def test_file_path_requires_text(self):
        with pytest.raises(ValueError):
            parse_file_path("")
        assert parse_file_path("/tmp/x.fasta") == "/tmp/x.fasta"

    def test_export_format_closed_set(self):
        assert parse_export_format("fasta") == "fasta"
        with pytest.raises(ValueError):
            parse_export_format("docx")

    def test_report_format_closed_set(self):
        assert parse_report_format("pdf") == "pdf"
        with pytest.raises(ValueError):
            parse_report_format("docx")

    def test_export_kind_closed_set(self):
        assert parse_export_kind("sequences") == "sequences"
        with pytest.raises(ValueError):
            parse_export_kind("everything")

    def test_search_query_and_pattern(self):
        with pytest.raises(ValueError):
            parse_search_query("")
        with pytest.raises(ValueError):
            parse_search_query("   ")
        assert parse_search_query("pUC19") == "pUC19"
        with pytest.raises(ValueError):
            parse_search_pattern("")
        assert parse_search_pattern("ATG") == "ATG"
