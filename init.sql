CREATE SCHEMA IF NOT EXISTS hospital;
SET search_path TO hospital, public;

CREATE TABLE IF NOT EXISTS палаты (
    номер INTEGER PRIMARY KEY,
    отделение VARCHAR(50),
    вместимость INTEGER
);

CREATE TABLE IF NOT EXISTS пациенты (
    id SERIAL PRIMARY KEY,
    фио VARCHAR(100) NOT NULL,
    пол CHAR(1),
    возраст INTEGER,
    предварительный_диагноз TEXT,
    способ_поступления VARCHAR(50),
    дата_поступления DATE DEFAULT CURRENT_DATE,
    рост INTEGER,
    цвет_волос VARCHAR(20),
    особые_приметы TEXT,
    номер_палаты INTEGER REFERENCES палаты(номер) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS врачи (
    id SERIAL PRIMARY KEY,
    фио VARCHAR(100) NOT NULL,
    специализация VARCHAR(50),
    телефон VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS сотрудник (
    id SERIAL PRIMARY KEY,
    фио VARCHAR(100) NOT NULL,
    должность VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS переводы (
    id SERIAL PRIMARY KEY,
    пациент_id INTEGER NOT NULL REFERENCES пациенты(id) ON DELETE CASCADE,
    дата_перевода DATE NOT NULL,
    номер_палаты_из INTEGER REFERENCES палаты(номер),
    номер_палаты_в INTEGER REFERENCES палаты(номер),
    причина TEXT
);

CREATE TABLE IF NOT EXISTS выписки (
    id SERIAL PRIMARY KEY,
    пациент_id INTEGER NOT NULL UNIQUE REFERENCES пациенты(id) ON DELETE CASCADE,
    дата_выписки DATE NOT NULL,
    причина_выписки VARCHAR(100),
    рекомендации TEXT
);

CREATE TABLE IF NOT EXISTS медкарты (
    id SERIAL PRIMARY KEY,
    пациент_id INTEGER NOT NULL UNIQUE REFERENCES пациенты(id) ON DELETE CASCADE,
    диагноз TEXT,
    история_болезни TEXT
);

CREATE TABLE IF NOT EXISTS учетная_запись (
    логин VARCHAR(50) PRIMARY KEY,
    пароль VARCHAR(255) NOT NULL,
    роль VARCHAR(20) DEFAULT 'admin',
    активна INTEGER DEFAULT 1,
    владелец_фио VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS резервная_копия (
    id SERIAL PRIMARY KEY,
    дата_время TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    путь TEXT NOT NULL,
    размер_байт BIGINT,
    создал_фио VARCHAR(100)
);

CREATE OR REPLACE FUNCTION insert_patient(p_fio VARCHAR, p_pol CHAR, p_age INT, p_diag TEXT, p_room INT)
RETURNS VOID LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO пациенты(фио, пол, возраст, предварительный_диагноз, номер_палаты)
    VALUES (p_fio, p_pol, p_age, p_diag, p_room);
END;
$$;

CREATE OR REPLACE FUNCTION update_patient_diagnoz(p_diag TEXT, p_fio VARCHAR)
RETURNS VOID LANGUAGE plpgsql AS $$
BEGIN
    UPDATE пациенты SET предварительный_диагноз = p_diag WHERE фио = p_fio;
END;
$$;

CREATE OR REPLACE FUNCTION delete_patient(p_fio VARCHAR)
RETURNS VOID LANGUAGE plpgsql AS $$
BEGIN
    DELETE FROM пациенты WHERE фио = p_fio;
END;
$$;

CREATE OR REPLACE FUNCTION search_patient(pattern VARCHAR)
RETURNS TABLE(id INT, фио VARCHAR, пол CHAR, возраст INT, диагноз TEXT, палата INT)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT п.id, п.фио, п.пол, п.возраст, п.предварительный_диагноз, п.номер_палаты
    FROM пациенты п
    WHERE pattern = '' OR п.фио ILIKE '%' || pattern || '%'
    ORDER BY п.фио;
END;
$$;

CREATE OR REPLACE FUNCTION insert_doctor(p_fio VARCHAR, p_spec VARCHAR, p_phone VARCHAR)
RETURNS VOID LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO врачи(фио, специализация, телефон) VALUES (p_fio, p_spec, p_phone);
END;
$$;

CREATE OR REPLACE FUNCTION update_doctor(p_fio VARCHAR, p_spec VARCHAR, p_phone VARCHAR)
RETURNS VOID LANGUAGE plpgsql AS $$
BEGIN
    UPDATE врачи SET специализация = p_spec, телефон = p_phone WHERE фио = p_fio;
END;
$$;

CREATE OR REPLACE FUNCTION delete_doctor(p_fio VARCHAR)
RETURNS VOID LANGUAGE plpgsql AS $$
BEGIN
    DELETE FROM врачи WHERE фио = p_fio;
END;
$$;

CREATE OR REPLACE FUNCTION search_doctor(pattern VARCHAR)
RETURNS TABLE(id INT, фио VARCHAR, специализация VARCHAR, телефон VARCHAR)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT в.id, в.фио, в.специализация, в.телефон FROM врачи в
    WHERE pattern = '' OR в.фио ILIKE '%' || pattern || '%';
END;
$$;

CREATE OR REPLACE FUNCTION insert_room(p_num INT, p_dep VARCHAR, p_cap INT)
RETURNS VOID LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO палаты(номер, отделение, вместимость) VALUES (p_num, p_dep, p_cap);
END;
$$;

CREATE OR REPLACE FUNCTION update_room(p_num INT, p_dep VARCHAR, p_cap INT)
RETURNS VOID LANGUAGE plpgsql AS $$
BEGIN
    UPDATE палаты SET отделение = p_dep, вместимость = p_cap WHERE номер = p_num;
END;
$$;

CREATE OR REPLACE FUNCTION delete_room(p_num INT)
RETURNS VOID LANGUAGE plpgsql AS $$
BEGIN
    DELETE FROM палаты WHERE номер = p_num;
END;
$$;

CREATE OR REPLACE FUNCTION search_room(pattern VARCHAR)
RETURNS TABLE(номер INT, отделение VARCHAR, вместимость INT)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT п.номер, п.отделение, п.вместимость FROM палаты п
    WHERE pattern = '' OR п.номер::TEXT ILIKE '%' || pattern || '%';
END;
$$;

CREATE OR REPLACE FUNCTION insert_transfer(p_fio VARCHAR, p_from INT, p_to INT, p_date VARCHAR, p_reason TEXT)
RETURNS VOID LANGUAGE plpgsql AS $$
DECLARE
    v_pid INT;
    v_adm DATE;
BEGIN
    SELECT id, дата_поступления INTO v_pid, v_adm FROM пациенты WHERE фио = p_fio LIMIT 1;
    IF NOT FOUND THEN RAISE EXCEPTION 'Пациент не найден'; END IF;
    IF p_date::DATE < v_adm THEN RAISE EXCEPTION 'Дата перевода раньше даты поступления'; END IF;
    INSERT INTO переводы(пациент_id, дата_перевода, номер_палаты_из, номер_палаты_в, причина)
    VALUES (v_pid, p_date::DATE, p_from, p_to, p_reason);
    UPDATE пациенты SET номер_палаты = p_to WHERE id = v_pid;
END;
$$;

CREATE OR REPLACE FUNCTION search_transfer(pattern VARCHAR)
RETURNS TABLE(id INT, пациент VARCHAR, дата DATE, из INT, в INT, причина TEXT)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT т.id, п.фио, т.дата_перевода, т.номер_палаты_из, т.номер_палаты_в, т.причина
    FROM переводы т JOIN пациенты п ON п.id = т.пациент_id
    WHERE pattern = '' OR п.фио ILIKE '%' || pattern || '%';
END;
$$;

CREATE OR REPLACE FUNCTION insert_discharge(p_fio VARCHAR, p_date VARCHAR, p_out VARCHAR, p_rec TEXT)
RETURNS VOID LANGUAGE plpgsql AS $$
DECLARE
    v_pid INT;
    v_adm DATE;
BEGIN
    SELECT id, дата_поступления INTO v_pid, v_adm FROM пациенты WHERE фио = p_fio LIMIT 1;
    IF NOT FOUND THEN RAISE EXCEPTION 'Пациент не найден'; END IF;
    IF p_date::DATE < v_adm THEN RAISE EXCEPTION 'Дата выписки раньше даты поступления'; END IF;
    INSERT INTO выписки(пациент_id, дата_выписки, причина_выписки, рекомендации)
    VALUES (v_pid, p_date::DATE, p_out, p_rec);
END;
$$;

CREATE OR REPLACE FUNCTION search_discharge(pattern VARCHAR)
RETURNS TABLE(id INT, пациент VARCHAR, дата DATE, исход VARCHAR, рекомендации TEXT)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT в.id, п.фио, в.дата_выписки, в.причина_выписки, в.рекомендации
    FROM выписки в JOIN пациенты п ON п.id = в.пациент_id
    WHERE pattern = '' OR п.фио ILIKE '%' || pattern || '%';
END;
$$;

CREATE OR REPLACE FUNCTION insert_medcard(p_fio VARCHAR, p_diag TEXT, p_hist TEXT)
RETURNS VOID LANGUAGE plpgsql AS $$
DECLARE v_pid INT;
BEGIN
    SELECT id INTO v_pid FROM пациенты WHERE фио = p_fio LIMIT 1;
    INSERT INTO медкарты(пациент_id, диагноз, история_болезни) VALUES (v_pid, p_diag, p_hist);
END;
$$;

CREATE OR REPLACE FUNCTION search_medcard(pattern VARCHAR)
RETURNS TABLE(id INT, пациент VARCHAR, диагноз TEXT, история TEXT)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT м.id, п.фио, м.диагноз, м.история_болезни
    FROM медкарты м JOIN пациенты п ON п.id = м.пациент_id
    WHERE pattern = '' OR п.фио ILIKE '%' || pattern || '%';
END;
$$;

CREATE OR REPLACE FUNCTION insert_account(p_login VARCHAR, p_pwd VARCHAR, p_role VARCHAR, p_act INT, p_owner VARCHAR)
RETURNS VOID LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO учетная_запись(логин, пароль, роль, активна, владелец_фио)
    VALUES (p_login, p_pwd, p_role, p_act, p_owner);
END;
$$;

CREATE OR REPLACE FUNCTION search_account(pattern VARCHAR)
RETURNS TABLE(логин VARCHAR, роль VARCHAR, активна INT, владелец VARCHAR)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT у.логин, у.роль, у.активна, у.владелец_фио FROM учетная_запись у
    WHERE pattern = '' OR у.логин ILIKE '%' || pattern || '%';
END;
$$;

CREATE OR REPLACE FUNCTION create_backup(p_path TEXT, p_size BIGINT, p_user VARCHAR)
RETURNS VOID LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO резервная_копия(путь, размер_байт, создал_фио) VALUES (p_path, p_size, p_user);
END;
$$;

CREATE OR REPLACE FUNCTION get_patient_room_phone(p_fio VARCHAR)
RETURNS TABLE(фио VARCHAR, возраст INT, палата INT, телефон VARCHAR) LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT п.фио, п.возраст, п.номер_палаты, ('+7 (495) 123-0' || COALESCE(п.номер_палаты::TEXT, '0'))::VARCHAR
    FROM пациенты п WHERE п.фио ILIKE p_fio || '%' ORDER BY п.возраст;
END;
$$;

CREATE OR REPLACE FUNCTION list_patients_by_date(p_date VARCHAR)
RETURNS TABLE(дата DATE, палата INT, фио VARCHAR, возраст INT, дата_поступления DATE) LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT p_date::DATE, п.номер_палаты, п.фио, п.возраст, п.дата_поступления
    FROM пациенты п
    WHERE п.дата_поступления <= p_date::DATE
      AND NOT EXISTS (SELECT 1 FROM выписки в WHERE в.пациент_id = п.id AND в.дата_выписки <= p_date::DATE)
    ORDER BY п.номер_палаты;
END;
$$;

CREATE OR REPLACE FUNCTION list_female_patients_by_age(min_age INT)
RETURNS TABLE(дата DATE, фио VARCHAR, возраст INT) LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT CURRENT_DATE, п.фио, п.возраст FROM пациенты п
    WHERE п.пол = 'Ж' AND п.возраст >= min_age;
END;
$$;

INSERT INTO палаты VALUES (101, 'Терапия', 4), (102, 'Хирургия', 3), (202, 'Кардиология', 2) ON CONFLICT DO NOTHING;
INSERT INTO учетная_запись VALUES ('admin', 'admin123', 'admin', 1, 'Елисеев Алексей Александрович') ON CONFLICT DO NOTHING;
INSERT INTO сотрудник(фио, должность) VALUES ('Елисеев Алексей Александрович', 'Администратор') ON CONFLICT DO NOTHING;
INSERT INTO пациенты(фио, пол, возраст, предварительный_диагноз, номер_палаты)
VALUES ('Смирнова Анна Петровна', 'Ж', 38, 'ОРВИ', 101), ('Иванов Иван Иванович', 'М', 45, 'Гипертония', 102);