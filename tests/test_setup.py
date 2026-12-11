import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('setup_receiver',
            Path(__file__).resolve().parents[1] / 'scripts/setup-receiver.py')
setup_receiver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup_receiver)


class PasswordOutputTests(unittest.TestCase):
    def test_extracts_only_account_hash_after_warning(self):
        output = 'Warning: File has world readable permissions.\nclassroom:$7$testhash\n'
        self.assertEqual(setup_receiver.password_file_from_output(output),
                         'classroom:$7$testhash\n')

    def test_normal_output(self):
        self.assertEqual(setup_receiver.password_file_from_output('classroom:$7$testhash\r\n'),
                         'classroom:$7$testhash\n')

    def test_rejects_missing_or_ambiguous_hash(self):
        for output in ['', 'Warning only', 'classroom:plaintext\n',
                       'classroom:$7$one\nclassroom:$7$two\n']:
            with self.subTest(output=output), self.assertRaises(RuntimeError):
                setup_receiver.password_file_from_output(output)


if __name__ == '__main__':
    unittest.main()
