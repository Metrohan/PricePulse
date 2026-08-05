import pytest
from app.core.normalizer import normalize


class TestNormalize:
    def test_lowercase(self) -> None:
        assert normalize("iPhone") == "iphone"

    def test_turkish_i(self) -> None:
        # İ (dotted capital) must map to i, not I
        assert normalize("İNDİRİM") == "indirim"

    def test_turkish_i_dotless(self) -> None:
        # I (dotless capital) must map to ı
        assert normalize("INDIRIM") == "ındırım"

    def test_turkish_chars(self) -> None:
        assert normalize("ĞŞÜÖÇ") == "ğşüöç"

    def test_nfkc_ligature(self) -> None:
        # ﬁ (U+FB01 fi ligature) → fi via NFKC
        assert normalize("ﬁ") == "fi"

    def test_punctuation_stripped(self) -> None:
        assert normalize("iPhone 15!") == "iphone 15"
        assert normalize("apple (iphone)") == "apple iphone"

    def test_extra_whitespace_collapsed(self) -> None:
        assert normalize("  iphone   15  ") == "iphone 15"

    def test_mixed(self) -> None:
        assert normalize("  İPhone-15 Pro!  ") == "iphone 15 pro"

    def test_empty_string(self) -> None:
        assert normalize("") == ""

    def test_numbers_preserved(self) -> None:
        assert normalize("128 GB") == "128 gb"

    def test_already_normalized(self) -> None:
        result = normalize("iphone 15")
        assert normalize(result) == result  # idempotent
