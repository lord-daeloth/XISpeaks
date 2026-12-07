import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'voice_editor'))
from sample_text import choose_line, DEFAULT_SAMPLE_TEXT, CALIBRATION_TEXT
class SampleTextTests(unittest.TestCase):
    def test_review_collection(self):
        self.assertEqual(len(DEFAULT_SAMPLE_TEXT.splitlines()),120)
        self.assertIn(choose_line(DEFAULT_SAMPLE_TEXT),DEFAULT_SAMPLE_TEXT.splitlines())
    def test_no_repeat_or_empty_choices(self):
        self.assertEqual(choose_line(" first \n\nsecond\nfirst",'first'),'second')
    def test_single_line(self):
        self.assertEqual(choose_line(CALIBRATION_TEXT,CALIBRATION_TEXT),CALIBRATION_TEXT)
    def test_validation(self):
        for text in (' \n ', 'a'*1201):
            with self.assertRaises(ValueError):choose_line(text)
