import unittest
from unittest.mock import MagicMock, patch
from clinic_gui_final import safe_int, LoginWindow, ClinicApp


class TestSafeInt(unittest.TestCase):
    def test_valid_int(self):
        self.assertEqual(safe_int("42"), 42)
        self.assertEqual(safe_int("0"), 0)
        self.assertEqual(safe_int("-10"), -10)

    def test_invalid_int(self):
        self.assertIsNone(safe_int("abc"))
        self.assertIsNone(safe_int("12.5"))
        self.assertIsNone(safe_int(""))
        self.assertIsNone(safe_int(None))

    def test_with_default(self):
        self.assertEqual(safe_int("abc", default=0), 0)
        self.assertEqual(safe_int("123", default=999), 123)


class TestLoginWindow(unittest.TestCase):
    @patch('tkinter.messagebox.showerror')
    def test_check_login_success(self, mock_showerror):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_cursor.fetchone.return_value = (1,)
        with patch('tkinter.Toplevel'):
            login = LoginWindow(MagicMock(), mock_conn)
            login.login_entry = MagicMock()
            login.login_entry.get.return_value = "admin"
            login.pass_entry = MagicMock()
            login.pass_entry.get.return_value = "pass"
            login.top = MagicMock()
            login.check_login()
            self.assertTrue(login.login_successful)
            mock_showerror.assert_not_called()

    @patch('tkinter.messagebox.showerror')
    def test_check_login_fail(self, mock_showerror):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_cursor.fetchone.return_value = None
        with patch('tkinter.Toplevel'):
            login = LoginWindow(MagicMock(), mock_conn)
            login.login_entry = MagicMock()
            login.login_entry.get.return_value = "wrong"
            login.pass_entry = MagicMock()
            login.pass_entry.get.return_value = "wrong"
            login.check_login()
            mock_showerror.assert_called_once()
            self.assertFalse(login.login_successful)


class TestClinicApp(unittest.TestCase):
    def setUp(self):
        with patch('tkinter.ttk.Notebook'):
            self.app = ClinicApp(MagicMock(), MagicMock())
            self.app.call_proc = MagicMock(return_value=True)
            self.app.call_func = MagicMock(return_value=(["col1", "col2"], []))
            self.app.show_patients = MagicMock()
            self.app.p_fio = MagicMock()
            self.app.p_pol = MagicMock()
            self.app.p_age = MagicMock()
            self.app.p_diag = MagicMock()
            self.app.p_room = MagicMock()
            self.app.s1 = MagicMock()
            self.app.s2 = MagicMock()
            self.app.s3 = MagicMock()
            self.app._display = MagicMock()

    def test_add_patient_no_fio(self):
        self.app.p_fio.get.return_value = ""
        with patch('tkinter.messagebox.showwarning') as mock_warning:
            self.app.add_patient()
            mock_warning.assert_called_once_with("Внимание", "Введите ФИО")
        self.app.call_proc.assert_not_called()

    def test_add_patient_success(self):
        self.app.p_fio.get.return_value = "Петров"
        self.app.p_pol.get.return_value = "М"
        self.app.p_age.get.return_value = "30"
        self.app.p_diag.get.return_value = "Грипп"
        self.app.p_room.get.return_value = "101"
        self.app.add_patient()
        self.app.call_proc.assert_called_once_with('insert_patient', 'Петров', 'М', 30, 'Грипп', 101)

    def test_update_patient(self):
        self.app.p_fio.get.return_value = "Сидоров"
        self.app.p_diag.get.return_value = "Ангина"
        self.app.update_patient()
        self.app.call_proc.assert_called_once_with('update_patient_diagnoz', 'Ангина', 'Сидоров')

    def test_delete_patient_confirm(self):
        self.app.p_fio.get.return_value = "Кузнецов"
        with patch('tkinter.messagebox.askyesno', return_value=True):
            self.app.delete_patient()
            self.app.call_proc.assert_called_once_with('delete_patient', 'Кузнецов')

    def test_delete_patient_cancel(self):
        self.app.p_fio.get.return_value = "Кузнецов"
        with patch('tkinter.messagebox.askyesno', return_value=False):
            self.app.delete_patient()
            self.app.call_proc.assert_not_called()

    def test_spec1(self):
        self.app.s1.get.return_value = "Иванов"
        self.app.spec1()
        self.app.call_func.assert_called_once_with('get_patient_room_phone', 'Иванов')

    def test_spec2(self):
        self.app.s2.get.return_value = "2025-06-01"
        self.app.spec2()
        self.app.call_func.assert_called_once_with('list_patients_by_date', '2025-06-01')

    def test_spec3_invalid_age(self):
        self.app.s3.get.return_value = "не число"
        with patch('tkinter.messagebox.showerror') as mock_error:
            self.app.spec3()
            mock_error.assert_called_once_with("Ошибка", "Введите целый возраст")
        self.app.call_func.assert_not_called()

    def test_spec3_valid_age(self):
        self.app.s3.get.return_value = "50"
        self.app.spec3()
        self.app.call_func.assert_called_once_with('list_female_patients_by_age', 50)


if __name__ == "__main__":
    unittest.main()