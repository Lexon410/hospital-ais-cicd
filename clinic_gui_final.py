import os
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import psycopg2

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "postgres")
DB_USER = os.getenv("DB_USER", "postgres")


def safe_int(value, default=None):
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


class LoginWindow:
    def __init__(self, parent, conn):
        self.parent = parent
        self.conn = conn
        self.top = tk.Toplevel(parent)
        self.top.title("Вход в систему")
        self.top.geometry("300x150")
        self.top.resizable(False, False)

        ttk.Label(self.top, text="Логин:").grid(row=0, column=0, padx=10, pady=10, sticky='e')
        self.login_entry = ttk.Entry(self.top)
        self.login_entry.grid(row=0, column=1, padx=10, pady=10)

        ttk.Label(self.top, text="Пароль:").grid(row=1, column=0, padx=10, pady=5, sticky='e')
        self.pass_entry = ttk.Entry(self.top, show='*')
        self.pass_entry.grid(row=1, column=1, padx=10, pady=5)

        ttk.Button(self.top, text="Войти", command=self.check_login).grid(row=2, column=0, columnspan=2, pady=15)
        self.top.protocol("WM_DELETE_WINDOW", self.on_close)
        self.login_successful = False

    def check_login(self):
        login = self.login_entry.get().strip()
        pwd = self.pass_entry.get().strip()
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    "SELECT 1 FROM учетная_запись WHERE логин=%s AND пароль=%s AND активна=1",
                    (login, pwd)
                )
                if cur.fetchone():
                    self.login_successful = True
                    self.top.destroy()
                else:
                    messagebox.showerror("Ошибка", "Неверный логин/пароль или учётная запись заблокирована.")
        except Exception as e:
            messagebox.showerror("Ошибка базы данных", str(e))

    def on_close(self):
        self.login_successful = False
        self.top.destroy()


class ClinicApp:
    def __init__(self, root, conn):
        self.conn = conn
        self.root = root
        self.root.title("Медицинская клиника – GUI")
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill='both', expand=True)

        self.create_patients_tab()
        self.create_doctors_tab()
        self.create_rooms_tab()
        self.create_transfers_tab()
        self.create_discharges_tab()
        self.create_medcards_tab()
        self.create_accounts_tab()
        self.create_backup_tab()
        self.create_special_tab()

    def call_proc(self, proc_name, *args):
        try:
            with self.conn.cursor() as cur:
                placeholders = ','.join(['%s'] * len(args))
                cur.execute(f"SELECT {proc_name}({placeholders})", args)
            return True
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
            return False

    def call_func(self, func_name, *args):
        try:
            with self.conn.cursor() as cur:
                placeholders = ','.join(['%s'] * len(args))
                cur.execute(f"SELECT * FROM {func_name}({placeholders})", args)
                rows = cur.fetchall()
                cols = [desc[0] for desc in cur.description]
            return cols, rows
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
            return None, None

    def refresh_table(self, tree, func_name, *args):
        cols, rows = self.call_func(func_name, *args)
        if rows is not None:
            tree.delete(*tree.get_children())
            tree['columns'] = cols
            for col in cols:
                tree.heading(col, text=col)
                tree.column(col, width=120)
            for row in rows:
                tree.insert('', 'end', values=row)

    def create_patients_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Пациенты")
        ttk.Label(frame, text="ФИО").grid(row=0, column=0, sticky='w')
        self.p_fio = ttk.Entry(frame)
        self.p_fio.grid(row=0, column=1)
        ttk.Label(frame, text="Пол (М/Ж)").grid(row=1, column=0, sticky='w')
        self.p_pol = ttk.Entry(frame)
        self.p_pol.grid(row=1, column=1)
        ttk.Label(frame, text="Возраст").grid(row=2, column=0, sticky='w')
        self.p_age = ttk.Entry(frame)
        self.p_age.grid(row=2, column=1)
        ttk.Label(frame, text="Диагноз").grid(row=3, column=0, sticky='w')
        self.p_diag = ttk.Entry(frame)
        self.p_diag.grid(row=3, column=1)
        ttk.Label(frame, text="Номер палаты").grid(row=4, column=0, sticky='w')
        self.p_room = ttk.Entry(frame)
        self.p_room.grid(row=4, column=1)

        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=5, column=0, columnspan=2, pady=5)
        ttk.Button(btn_frame, text="Добавить", command=self.add_patient).pack(side='left')
        ttk.Button(btn_frame, text="Обновить диагноз", command=self.update_patient).pack(side='left')
        ttk.Button(btn_frame, text="Удалить", command=self.delete_patient).pack(side='left')
        ttk.Button(btn_frame, text="Показать всех", command=self.show_patients).pack(side='left')

        ttk.Label(frame, text="Поиск по ФИО").grid(row=6, column=0, sticky='w')
        self.p_search = ttk.Entry(frame)
        self.p_search.grid(row=6, column=1)
        ttk.Button(frame, text="Искать", command=self.search_patients).grid(row=7, column=0, columnspan=2)

        self.p_tree = ttk.Treeview(frame, show='headings')
        self.p_tree.grid(row=8, column=0, columnspan=2, sticky='nsew')
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(8, weight=1)

    def add_patient(self):
        fio = self.p_fio.get().strip()
        pol = self.p_pol.get().strip()
        age = safe_int(self.p_age.get())
        diag = self.p_diag.get().strip() or None
        room = safe_int(self.p_room.get())
        if not fio:
            messagebox.showwarning("Внимание", "Введите ФИО")
            return
        self.call_proc('insert_patient', fio, pol, age, diag, room)
        self.show_patients()

    def update_patient(self):
        fio = self.p_fio.get().strip()
        diag = self.p_diag.get().strip()
        if not fio:
            messagebox.showwarning("Внимание", "Введите ФИО пациента")
            return
        self.call_proc('update_patient_diagnoz', diag, fio)
        self.show_patients()

    def delete_patient(self):
        fio = self.p_fio.get().strip()
        if not fio:
            messagebox.showwarning("Внимание", "Введите ФИО пациента")
            return
        if messagebox.askyesno("Подтверждение", f"Удалить пациента {fio}?"):
            self.call_proc('delete_patient', fio)
            self.show_patients()

    def show_patients(self):
        self.refresh_table(self.p_tree, 'search_patient', '')

    def search_patients(self):
        self.refresh_table(self.p_tree, 'search_patient', self.p_search.get().strip())

    def create_doctors_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Врачи")
        ttk.Label(frame, text="ФИО").grid(row=0, column=0)
        self.d_fio = ttk.Entry(frame)
        self.d_fio.grid(row=0, column=1)
        ttk.Label(frame, text="Специализация").grid(row=1, column=0)
        self.d_spec = ttk.Entry(frame)
        self.d_spec.grid(row=1, column=1)
        ttk.Label(frame, text="Телефон").grid(row=2, column=0)
        self.d_phone = ttk.Entry(frame)
        self.d_phone.grid(row=2, column=1)
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=3, column=0, columnspan=2, pady=5)
        ttk.Button(btn_frame, text="Добавить", command=self.add_doctor).pack(side='left')
        ttk.Button(btn_frame, text="Изменить", command=self.update_doctor).pack(side='left')
        ttk.Button(btn_frame, text="Удалить", command=self.delete_doctor).pack(side='left')
        ttk.Button(btn_frame, text="Показать всех", command=self.show_doctors).pack(side='left')
        ttk.Label(frame, text="Поиск").grid(row=4, column=0)
        self.d_search = ttk.Entry(frame)
        self.d_search.grid(row=4, column=1)
        ttk.Button(frame, text="Искать", command=self.search_doctors).grid(row=5, column=0, columnspan=2)
        self.d_tree = ttk.Treeview(frame, show='headings')
        self.d_tree.grid(row=6, column=0, columnspan=2, sticky='nsew')
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(6, weight=1)

    def add_doctor(self):
        fio = self.d_fio.get().strip()
        if not fio:
            messagebox.showwarning("Внимание", "Введите ФИО врача")
            return
        self.call_proc('insert_doctor', fio, self.d_spec.get().strip(), self.d_phone.get().strip())
        self.show_doctors()

    def update_doctor(self):
        fio = self.d_fio.get().strip()
        if not fio:
            messagebox.showwarning("Внимание", "Введите ФИО врача")
            return
        self.call_proc('update_doctor', fio, self.d_spec.get().strip(), self.d_phone.get().strip())
        self.show_doctors()

    def delete_doctor(self):
        fio = self.d_fio.get().strip()
        if not fio:
            messagebox.showwarning("Внимание", "Введите ФИО врача")
            return
        if messagebox.askyesno("Подтверждение", f"Удалить врача {fio}?"):
            self.call_proc('delete_doctor', fio)
            self.show_doctors()

    def show_doctors(self):
        self.refresh_table(self.d_tree, 'search_doctor', '')

    def search_doctors(self):
        self.refresh_table(self.d_tree, 'search_doctor', self.d_search.get().strip())

    def create_rooms_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Палаты")
        ttk.Label(frame, text="Номер").grid(row=0, column=0)
        self.r_num = ttk.Entry(frame)
        self.r_num.grid(row=0, column=1)
        ttk.Label(frame, text="Отделение").grid(row=1, column=0)
        self.r_dep = ttk.Entry(frame)
        self.r_dep.grid(row=1, column=1)
        ttk.Label(frame, text="Вместимость").grid(row=2, column=0)
        self.r_cap = ttk.Entry(frame)
        self.r_cap.grid(row=2, column=1)
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=3, column=0, columnspan=2, pady=5)
        ttk.Button(btn_frame, text="Добавить", command=self.add_room).pack(side='left')
        ttk.Button(btn_frame, text="Изменить", command=self.update_room).pack(side='left')
        ttk.Button(btn_frame, text="Удалить", command=self.delete_room).pack(side='left')
        ttk.Button(btn_frame, text="Показать все", command=self.show_rooms).pack(side='left')
        ttk.Label(frame, text="Поиск").grid(row=4, column=0)
        self.r_search = ttk.Entry(frame)
        self.r_search.grid(row=4, column=1)
        ttk.Button(frame, text="Искать", command=self.search_rooms).grid(row=5, column=0, columnspan=2)
        self.r_tree = ttk.Treeview(frame, show='headings')
        self.r_tree.grid(row=6, column=0, columnspan=2, sticky='nsew')
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(6, weight=1)

    def add_room(self):
        num = safe_int(self.r_num.get())
        cap = safe_int(self.r_cap.get())
        if num is None or cap is None:
            messagebox.showwarning("Внимание", "Номер и вместимость должны быть числами")
            return
        self.call_proc('insert_room', num, self.r_dep.get().strip(), cap)
        self.show_rooms()

    def update_room(self):
        num = safe_int(self.r_num.get())
        cap = safe_int(self.r_cap.get())
        if num is None or cap is None:
            messagebox.showwarning("Внимание", "Номер и вместимость должны быть числами")
            return
        self.call_proc('update_room', num, self.r_dep.get().strip(), cap)
        self.show_rooms()

    def delete_room(self):
        num = safe_int(self.r_num.get())
        if num is None:
            messagebox.showwarning("Внимание", "Введите номер палаты")
            return
        if messagebox.askyesno("Подтверждение", f"Удалить палату {num}?"):
            self.call_proc('delete_room', num)
            self.show_rooms()

    def show_rooms(self):
        self.refresh_table(self.r_tree, 'search_room', '')

    def search_rooms(self):
        self.refresh_table(self.r_tree, 'search_room', self.r_search.get().strip())

    def create_transfers_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Переводы")
        ttk.Label(frame, text="Пациент (ФИО)").grid(row=0, column=0)
        self.t_fio = ttk.Entry(frame)
        self.t_fio.grid(row=0, column=1)
        ttk.Label(frame, text="Из палаты").grid(row=1, column=0)
        self.t_from = ttk.Entry(frame)
        self.t_from.grid(row=1, column=1)
        ttk.Label(frame, text="В палату").grid(row=2, column=0)
        self.t_to = ttk.Entry(frame)
        self.t_to.grid(row=2, column=1)
        ttk.Label(frame, text="Дата (ГГГГ-ММ-ДД)").grid(row=3, column=0)
        self.t_date = ttk.Entry(frame)
        self.t_date.grid(row=3, column=1)
        ttk.Label(frame, text="Причина").grid(row=4, column=0)
        self.t_reason = ttk.Entry(frame)
        self.t_reason.grid(row=4, column=1)
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=5, column=0, columnspan=2, pady=5)
        ttk.Button(btn_frame, text="Добавить", command=self.add_transfer).pack(side='left')
        ttk.Button(btn_frame, text="Показать все", command=self.show_transfers).pack(side='left')
        ttk.Label(frame, text="Поиск").grid(row=6, column=0)
        self.t_search = ttk.Entry(frame)
        self.t_search.grid(row=6, column=1)
        ttk.Button(frame, text="Искать", command=self.search_transfers).grid(row=7, column=0, columnspan=2)
        self.t_tree = ttk.Treeview(frame, show='headings')
        self.t_tree.grid(row=8, column=0, columnspan=2, sticky='nsew')
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(8, weight=1)

    def add_transfer(self):
        fio = self.t_fio.get().strip()
        fr = safe_int(self.t_from.get())
        to = safe_int(self.t_to.get())
        if not fio or fr is None or to is None:
            messagebox.showwarning("Внимание", "Заполните ФИО, из палаты, в палату")
            return
        self.call_proc('insert_transfer', fio, fr, to, self.t_date.get().strip(), self.t_reason.get().strip())
        self.show_transfers()

    def show_transfers(self):
        self.refresh_table(self.t_tree, 'search_transfer', '')

    def search_transfers(self):
        self.refresh_table(self.t_tree, 'search_transfer', self.t_search.get().strip())

    def create_discharges_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Выписки")
        ttk.Label(frame, text="Пациент (ФИО)").grid(row=0, column=0)
        self.v_fio = ttk.Entry(frame)
        self.v_fio.grid(row=0, column=1)
        ttk.Label(frame, text="Дата (ГГГГ-ММ-ДД)").grid(row=1, column=0)
        self.v_date = ttk.Entry(frame)
        self.v_date.grid(row=1, column=1)
        ttk.Label(frame, text="Исход").grid(row=2, column=0)
        self.v_out = ttk.Entry(frame)
        self.v_out.grid(row=2, column=1)
        ttk.Label(frame, text="Рекомендации").grid(row=3, column=0)
        self.v_rec = ttk.Entry(frame)
        self.v_rec.grid(row=3, column=1)
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=5)
        ttk.Button(btn_frame, text="Добавить", command=self.add_discharge).pack(side='left')
        ttk.Button(btn_frame, text="Показать все", command=self.show_discharges).pack(side='left')
        ttk.Label(frame, text="Поиск").grid(row=5, column=0)
        self.v_search = ttk.Entry(frame)
        self.v_search.grid(row=5, column=1)
        ttk.Button(frame, text="Искать", command=self.search_discharges).grid(row=6, column=0, columnspan=2)
        self.v_tree = ttk.Treeview(frame, show='headings')
        self.v_tree.grid(row=7, column=0, columnspan=2, sticky='nsew')
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(7, weight=1)

    def add_discharge(self):
        fio = self.v_fio.get().strip()
        if not fio:
            messagebox.showwarning("Внимание", "Введите ФИО пациента")
            return
        self.call_proc('insert_discharge', fio, self.v_date.get().strip(), self.v_out.get().strip(), self.v_rec.get().strip())
        self.show_discharges()

    def show_discharges(self):
        self.refresh_table(self.v_tree, 'search_discharge', '')

    def search_discharges(self):
        self.refresh_table(self.v_tree, 'search_discharge', self.v_search.get().strip())

    def create_medcards_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Медкарты")
        ttk.Label(frame, text="Пациент (ФИО)").grid(row=0, column=0)
        self.m_fio = ttk.Entry(frame)
        self.m_fio.grid(row=0, column=1)
        ttk.Label(frame, text="Диагноз").grid(row=1, column=0)
        self.m_diag = ttk.Entry(frame)
        self.m_diag.grid(row=1, column=1)
        ttk.Label(frame, text="История").grid(row=2, column=0)
        self.m_hist = ttk.Entry(frame)
        self.m_hist.grid(row=2, column=1)
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=3, column=0, columnspan=2, pady=5)
        ttk.Button(btn_frame, text="Добавить", command=self.add_medcard).pack(side='left')
        ttk.Button(btn_frame, text="Показать все", command=self.show_medcards).pack(side='left')
        ttk.Label(frame, text="Поиск").grid(row=4, column=0)
        self.m_search = ttk.Entry(frame)
        self.m_search.grid(row=4, column=1)
        ttk.Button(frame, text="Искать", command=self.search_medcards).grid(row=5, column=0, columnspan=2)
        self.m_tree = ttk.Treeview(frame, show='headings')
        self.m_tree.grid(row=6, column=0, columnspan=2, sticky='nsew')
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(6, weight=1)

    def add_medcard(self):
        fio = self.m_fio.get().strip()
        if not fio:
            messagebox.showwarning("Внимание", "Введите ФИО пациента")
            return
        self.call_proc('insert_medcard', fio, self.m_diag.get().strip(), self.m_hist.get().strip())
        self.show_medcards()

    def show_medcards(self):
        self.refresh_table(self.m_tree, 'search_medcard', '')

    def search_medcards(self):
        self.refresh_table(self.m_tree, 'search_medcard', self.m_search.get().strip())

    def create_accounts_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Учётные записи")
        ttk.Label(frame, text="Логин").grid(row=0, column=0)
        self.a_login = ttk.Entry(frame)
        self.a_login.grid(row=0, column=1)
        ttk.Label(frame, text="Пароль").grid(row=1, column=0)
        self.a_pwd = ttk.Entry(frame, show='*')
        self.a_pwd.grid(row=1, column=1)
        ttk.Label(frame, text="Роль").grid(row=2, column=0)
        self.a_role = ttk.Entry(frame)
        self.a_role.grid(row=2, column=1)
        ttk.Label(frame, text="Активна (1/0)").grid(row=3, column=0)
        self.a_active = ttk.Entry(frame)
        self.a_active.grid(row=3, column=1)
        ttk.Label(frame, text="Владелец (ФИО сотрудника)").grid(row=4, column=0)
        self.a_owner = ttk.Entry(frame)
        self.a_owner.grid(row=4, column=1)
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=5, column=0, columnspan=2, pady=5)
        ttk.Button(btn_frame, text="Добавить", command=self.add_account).pack(side='left')
        ttk.Button(btn_frame, text="Показать все", command=self.show_accounts).pack(side='left')
        ttk.Label(frame, text="Поиск").grid(row=6, column=0)
        self.a_search = ttk.Entry(frame)
        self.a_search.grid(row=6, column=1)
        ttk.Button(frame, text="Искать", command=self.search_accounts).grid(row=7, column=0, columnspan=2)
        self.a_tree = ttk.Treeview(frame, show='headings')
        self.a_tree.grid(row=8, column=0, columnspan=2, sticky='nsew')
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(8, weight=1)

    def add_account(self):
        login = self.a_login.get().strip()
        if not login:
            messagebox.showwarning("Внимание", "Введите логин")
            return
        self.call_proc(
            'insert_account', login, self.a_pwd.get().strip(),
            self.a_role.get().strip(), safe_int(self.a_active.get(), 1), self.a_owner.get().strip()
        )
        self.show_accounts()

    def show_accounts(self):
        self.refresh_table(self.a_tree, 'search_account', '')

    def search_accounts(self):
        self.refresh_table(self.a_tree, 'search_account', self.a_search.get().strip())

    def create_backup_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Бэкапы")
        ttk.Label(frame, text="Путь").grid(row=0, column=0)
        self.b_path = ttk.Entry(frame)
        self.b_path.grid(row=0, column=1)
        ttk.Label(frame, text="Размер (байт)").grid(row=1, column=0)
        self.b_size = ttk.Entry(frame)
        self.b_size.grid(row=1, column=1)
        ttk.Label(frame, text="Сотрудник (создатель)").grid(row=2, column=0)
        self.b_user = ttk.Combobox(frame)
        self.b_user.grid(row=2, column=1)
        try:
            with self.conn.cursor() as cur:
                cur.execute("SELECT фио FROM сотрудник ORDER BY фио")
                employees = [row[0] for row in cur.fetchall()]
        except Exception:
            employees = []
        self.b_user['values'] = employees
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=3, column=0, columnspan=2, pady=5)
        ttk.Button(btn_frame, text="Создать копию", command=self.create_backup).pack(side='left')
        ttk.Button(btn_frame, text="Обновить список", command=self.show_backups).pack(side='left')
        self.b_tree = ttk.Treeview(frame, show='headings')
        self.b_tree.grid(row=4, column=0, columnspan=2, sticky='nsew')
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(4, weight=1)

    def create_backup(self):
        path = self.b_path.get().strip()
        try:
            size = int(self.b_size.get())
        except ValueError:
            messagebox.showerror("Ошибка", "Размер должен быть целым числом")
            return
        user = self.b_user.get().strip()
        if not user:
            messagebox.showerror("Ошибка", "Выберите сотрудника")
            return
        self.call_proc('create_backup', path, size, user)
        self.show_backups()

    def show_backups(self):
        try:
            with self.conn.cursor() as cur:
                cur.execute("SELECT дата_время, путь, размер_байт, создал_фио FROM резервная_копия ORDER BY дата_время DESC")
                rows = cur.fetchall()
            self.b_tree.delete(*self.b_tree.get_children())
            self.b_tree['columns'] = ['Дата', 'Путь', 'Размер', 'Создал']
            for col in self.b_tree['columns']:
                self.b_tree.heading(col, text=col)
                self.b_tree.column(col, width=120)
            for row in rows:
                self.b_tree.insert('', 'end', values=row)
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def create_special_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Спецзапросы")
        ttk.Label(frame, text="1. Телефон/палата по ФИО").grid(row=0, column=0, sticky='w')
        self.s1 = ttk.Entry(frame)
        self.s1.grid(row=0, column=1)
        ttk.Button(frame, text="Выполнить", command=self.spec1).grid(row=0, column=2)

        ttk.Label(frame, text="2. Список на дату (ГГГГ-ММ-ДД)").grid(row=1, column=0, sticky='w')
        self.s2 = ttk.Entry(frame)
        self.s2.grid(row=1, column=1)
        ttk.Button(frame, text="Выполнить", command=self.spec2).grid(row=1, column=2)

        ttk.Label(frame, text="3. Женщины старше N лет").grid(row=2, column=0, sticky='w')
        self.s3 = ttk.Entry(frame)
        self.s3.grid(row=2, column=1)
        ttk.Button(frame, text="Выполнить", command=self.spec3).grid(row=2, column=2)

        self.s_tree = ttk.Treeview(frame, show='headings')
        self.s_tree.grid(row=3, column=0, columnspan=3, sticky='nsew')
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(3, weight=1)

    def spec1(self):
        cols, rows = self.call_func('get_patient_room_phone', self.s1.get().strip())
        self._display(self.s_tree, cols, rows)

    def spec2(self):
        cols, rows = self.call_func('list_patients_by_date', self.s2.get().strip())
        self._display(self.s_tree, cols, rows)

    def spec3(self):
        try:
            age = int(self.s3.get())
        except ValueError:
            messagebox.showerror("Ошибка", "Введите целый возраст")
            return
        cols, rows = self.call_func('list_female_patients_by_age', age)
        self._display(self.s_tree, cols, rows)

    def _display(self, tree, cols, rows):
        if rows is not None:
            tree.delete(*tree.get_children())
            tree['columns'] = cols
            for col in cols:
                tree.heading(col, text=col)
                tree.column(col, width=120)
            for row in rows:
                tree.insert('', 'end', values=row)


if __name__ == "__main__":
    root_temp = tk.Tk()
    root_temp.withdraw()
    password_db = simpledialog.askstring(
        "Пароль БД", "Введите пароль для подключения к PostgreSQL (по умолчанию postgres):",
        show='*', parent=root_temp
    )
    root_temp.destroy()
    if not password_db:
        exit()
    try:
        conn = psycopg2.connect(
            host=DB_HOST, port=DB_PORT, database=DB_NAME,
            user=DB_USER, password=password_db, connect_timeout=5
        )
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SET search_path TO hospital, public;")
    except Exception as e:
        messagebox.showerror("Ошибка подключения", str(e))
        exit()

    root = tk.Tk()
    root.withdraw()
    login = LoginWindow(root, conn)
    root.wait_window(login.top)
    if login.login_successful:
        root.deiconify()
        app = ClinicApp(root, conn)
        root.mainloop()
    else:
        root.destroy()
    conn.close()