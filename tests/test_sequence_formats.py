"""Format parser/serializer contract tests (GenBank, CSV)."""

import pytest

from genestudio.algorithms import sequence_formats as sf

GENBANK = """LOCUS       NC_000001     60 bp    DNA     linear   SYN 01-JAN-2020
DEFINITION  Test sequence one.
ORGANISM    Escherichia coli
ACCESSION   NC_000001
ORIGIN      
        1 atgcCGTAcccgggtttaaacccgggttt  30
       31 aaacccgggtttaaacccgggtttaaacc  60
//
LOCUS       NC_000002     50 bp    DNA     linear   SYN 01-JAN-2020
DEFINITION  Second record.
ORIGIN      
        1 GGGCCCTTTAAAACCCGGGTTTAAACCCGG  30
       31 GTTTAAACCCGGGTTTAAACC        50
//
"""


def test_parse_genbank_multi_record():
    recs = sf.parse_genbank(GENBANK)
    assert len(recs) == 2
    assert "NC_000001" in recs[0][0]
    assert "Escherichia coli" in recs[0][0]
    assert recs[0][1] == "ATGCCGTACCCGGGTTTAAACCCGGGTTTAAACCCGGGTTTAAACCCGGGTTTAAACC"
    assert recs[1][1].startswith("GGGCCCTTT")


def test_parse_genbank_rejects_empty():
    with pytest.raises(ValueError):
        sf.parse_genbank("not a genbank file\n")


def test_parse_csv_basic():
    text = "header,sequence,organism\nseqA,ATGCGTAA,E.coli\nseqB,GGGGCCCC,Yeast\n"
    recs = sf.parse_csv(text)
    assert len(recs) == 2
    assert recs[0][0].startswith("seqA")
    assert "organism=E.coli" in recs[0][0]
    assert recs[0][1] == "ATGCGTAA"


def test_parse_csv_requires_sequence_column():
    with pytest.raises(ValueError):
        sf.parse_csv("name,foo\na,1\n")


def test_genbank_roundtrip():
    records = [{"header": "h1 | a definition", "sequence": "atgc" * 20,
                "notes": "comment"}]
    out = sf.to_genbank(records)
    recs = sf.parse_genbank(out)
    assert len(recs) == 1
    assert recs[0][1] == "ATGC" * 20
