import runpy
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch


# Load just the file parsers without importing the GUI or native libraries.
ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src/LunaTranslator/textio/textsource/filetrans.py"
with patch.dict(
    sys.modules,
    {
        "textio.textsource.textsourcebase": SimpleNamespace(basetext=object),
        "myutils.wrapper": SimpleNamespace(threader=None),
        "myutils.config": SimpleNamespace(globalconfig={}),
        "gui.usefulwidget": SimpleNamespace(request_for_something=None),
        "gobject": SimpleNamespace(),
        "NativeUtils": SimpleNamespace(),
    },
):
    parsevtt = runpy.run_path(str(SOURCE))["parsevtt"]


class WebVTTTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.source = Path(folder.name, "sample.vtt")
        self.output = Path(folder.name, "luna_sample.vtt")

    def check_cues(self, source, expected, translated):
        self.source.write_bytes(source.encode())
        parser = parsevtt(self.source)
        count = len(parser)
        texts = list(parser.load())
        for index, text in enumerate(texts):
            parser.save(index, text, "译" + text.replace("\n", "\n译"))
        del parser  # filetrans writes the output when it releases the parser.
        self.assertEqual(texts, expected)
        self.assertEqual(count, len(expected))
        self.assertEqual(self.output.read_bytes(), translated.encode())
        self.assertEqual(self.source.read_bytes(), source.encode())

    def test_identifier_and_settings(self):
        prefix = "WEBVTT\n\nintro\n00:00.000 --> 00:02.000 align:start\n"
        self.check_cues(
            prefix + "first\nsecond", ["first\nsecond"], prefix + "译first\n译second"
        )

    def test_block_names_as_identifiers(self):
        for name in ("STYLE", "REGION", "NOTE"):
            with self.subTest(name=name):
                prefix = f"WEBVTT\n\n{name}\n00:00.000 --> 00:02.000\n"
                self.check_cues(prefix + "first", ["first"], prefix + "译first")

    def test_multiline_then_another_cue(self):
        first = "WEBVTT\n\n00:00.000 --> 00:02.000\n"
        second = "\n\n00:02.000 --> 00:04.000\n"
        self.check_cues(
            first + "one\ntwo" + second + "three\n",
            ["one\ntwo", "three"],
            first + "译one\n译two" + second + "译three\n",
        )

    def test_non_cue_blocks_and_extra_blank_lines(self):
        prefix = (
            "WEBVTT\n\nSTYLE\n::cue { color: lime; }\n\n"
            "REGION\nid:top\nwidth:40%\n\nNOTE editor\nkeep this\n\n\n"
            "NOTEworthy\n00:00:01.000 --> 00:00:02.000 region:top\n"
        )
        suffix = "\n\nNOTE\tend\nkeep this too\n\nNOTE\nend\n"
        self.check_cues(
            prefix + "hello" + suffix, ["hello"], prefix + "译hello" + suffix
        )

    def test_bom_header_metadata_and_mixed_line_endings(self):
        prefix = (
            "\ufeffWEBVTT example\r\nKind: captions\r\nLanguage: en\r\n\r\n"
            "42\r\n00:00:01.000\t-->\t00:00:02.000 line:20%\r\n"
        )
        self.check_cues(
            prefix + "a\r\nb\nc\r\r", ["a\nb\nc"], prefix + "译a\r\n译b\n译c\r\r"
        )

    def test_empty_cue_and_unrecognized_block(self):
        data = "WEBVTT\r\n\r\n00:01.000 --> 00:02.000\r\n\r\nx --> y\r\nkeep\r\n"
        self.check_cues(data, [], data)

    def test_carriage_return_in_translation_cannot_add_lines(self):
        first = "WEBVTT\n\n00:00.000 --> 00:01.000\none\n\n"
        second = "00:01.000 --> 00:02.000\r\n"
        self.source.write_bytes((first + second + "two\r\nthree").encode())
        parser = parsevtt(self.source)
        parser.save(0, "one", "extra\rline")
        parser.save(1, "two\nthree", "TWO\rTHREE")
        del parser
        expected = first + second + "TWO\r\nTHREE"
        self.assertEqual(self.output.read_bytes(), expected.encode())

    def test_empty_translated_line_preserves_entire_cue(self):
        first = "WEBVTT\n\n00:00.000 --> 00:01.000\na\nb\nc\n\n"
        second = "00:01.000 --> 00:02.000\n"
        self.source.write_bytes((first + second + "d").encode())
        parser = parsevtt(self.source)
        parser.save(0, "a\nb\nc", "甲\n\n丙")
        parser.save(1, "d", "丁")
        del parser
        self.assertEqual(self.output.read_bytes(), (first + second + "丁").encode())

    def test_invalid_header_preserves_existing_output(self):
        self.source.write_bytes(b"WEBVTTX\n\n")
        self.output.write_bytes(b"previous")
        with self.assertRaisesRegex(Exception, "invalid"):
            parsevtt(self.source)
        self.assertEqual(self.output.read_bytes(), b"previous")


if __name__ == "__main__":
    unittest.main()
