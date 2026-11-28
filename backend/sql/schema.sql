CREATE DATABASE IF NOT EXISTS study_system
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_0900_ai_ci;

USE study_system;

CREATE TABLE IF NOT EXISTS sys_role (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    code VARCHAR(32) NOT NULL UNIQUE,
    name VARCHAR(80) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS department (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    code VARCHAR(32) NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS sys_user (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    role_id BIGINT NOT NULL,
    username VARCHAR(64) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    nickname VARCHAR(120) NOT NULL,
    email VARCHAR(160) NULL UNIQUE,
    phone VARCHAR(32) NULL,
    avatar_filename VARCHAR(255) NULL,
    status ENUM('active', 'disabled') NOT NULL DEFAULT 'active',
    last_login_at DATETIME NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_sys_user_role FOREIGN KEY (role_id) REFERENCES sys_role(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS student_profile (
    user_id BIGINT PRIMARY KEY,
    student_no VARCHAR(40) NOT NULL UNIQUE,
    department_id BIGINT NULL,
    major VARCHAR(120) NULL,
    grade_level VARCHAR(32) NULL,
    CONSTRAINT fk_student_profile_user FOREIGN KEY (user_id) REFERENCES sys_user(id) ON DELETE CASCADE,
    CONSTRAINT fk_student_profile_department FOREIGN KEY (department_id) REFERENCES department(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS teacher_profile (
    user_id BIGINT PRIMARY KEY,
    teacher_no VARCHAR(40) NOT NULL UNIQUE,
    department_id BIGINT NULL,
    title VARCHAR(80) NULL,
    CONSTRAINT fk_teacher_profile_user FOREIGN KEY (user_id) REFERENCES sys_user(id) ON DELETE CASCADE,
    CONSTRAINT fk_teacher_profile_department FOREIGN KEY (department_id) REFERENCES department(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS admin_profile (
    user_id BIGINT PRIMARY KEY,
    staff_no VARCHAR(40) NOT NULL UNIQUE,
    CONSTRAINT fk_admin_profile_user FOREIGN KEY (user_id) REFERENCES sys_user(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS course_category (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    code VARCHAR(40) NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS course (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    code VARCHAR(40) NOT NULL UNIQUE,
    title VARCHAR(180) NOT NULL,
    description TEXT NULL,
    category_id BIGINT NULL,
    teacher_id BIGINT NULL,
    credits DECIMAL(4, 1) NOT NULL DEFAULT 1.0,
    capacity INT NOT NULL DEFAULT 40,
    term VARCHAR(40) NOT NULL,
    status ENUM('active', 'inactive') NOT NULL DEFAULT 'active',
    created_by BIGINT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_course_category FOREIGN KEY (category_id) REFERENCES course_category(id) ON DELETE SET NULL,
    CONSTRAINT fk_course_teacher FOREIGN KEY (teacher_id) REFERENCES sys_user(id) ON DELETE SET NULL,
    CONSTRAINT fk_course_creator FOREIGN KEY (created_by) REFERENCES sys_user(id),
    CONSTRAINT chk_course_credits CHECK (credits > 0),
    CONSTRAINT chk_course_capacity CHECK (capacity > 0),
    INDEX idx_course_status_term (status, term),
    INDEX idx_course_teacher (teacher_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS course_schedule (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    course_id BIGINT NOT NULL,
    weekday TINYINT NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    room VARCHAR(120) NULL,
    CONSTRAINT fk_course_schedule_course FOREIGN KEY (course_id) REFERENCES course(id) ON DELETE CASCADE,
    CONSTRAINT chk_course_schedule_weekday CHECK (weekday BETWEEN 1 AND 7),
    CONSTRAINT chk_course_schedule_time CHECK (end_time > start_time),
    INDEX idx_course_schedule_course (course_id, weekday)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS enrollment (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    student_id BIGINT NOT NULL,
    course_id BIGINT NOT NULL,
    status ENUM('enrolled', 'dropped') NOT NULL DEFAULT 'enrolled',
    enrolled_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    dropped_at DATETIME NULL,
    CONSTRAINT fk_enrollment_student FOREIGN KEY (student_id) REFERENCES sys_user(id) ON DELETE CASCADE,
    CONSTRAINT fk_enrollment_course FOREIGN KEY (course_id) REFERENCES course(id) ON DELETE CASCADE,
    CONSTRAINT uq_enrollment_student_course UNIQUE (student_id, course_id),
    INDEX idx_enrollment_course_status (course_id, status),
    INDEX idx_enrollment_student_status (student_id, status)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS grade_record (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    enrollment_id BIGINT NOT NULL UNIQUE,
    score DECIMAL(5, 2) NULL,
    letter_grade VARCHAR(2) NULL,
    remarks VARCHAR(500) NULL,
    graded_by BIGINT NULL,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_grade_record_enrollment FOREIGN KEY (enrollment_id) REFERENCES enrollment(id) ON DELETE CASCADE,
    CONSTRAINT fk_grade_record_teacher FOREIGN KEY (graded_by) REFERENCES sys_user(id) ON DELETE SET NULL,
    CONSTRAINT chk_grade_score CHECK (score IS NULL OR (score >= 0 AND score <= 100))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS grade_audit_log (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    grade_record_id BIGINT NOT NULL,
    previous_score DECIMAL(5, 2) NULL,
    new_score DECIMAL(5, 2) NULL,
    previous_remarks VARCHAR(500) NULL,
    new_remarks VARCHAR(500) NULL,
    changed_by BIGINT NOT NULL,
    changed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_grade_audit_record FOREIGN KEY (grade_record_id) REFERENCES grade_record(id) ON DELETE CASCADE,
    CONSTRAINT fk_grade_audit_user FOREIGN KEY (changed_by) REFERENCES sys_user(id),
    INDEX idx_grade_audit_record_time (grade_record_id, changed_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS auth_session (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    token_id CHAR(36) NOT NULL UNIQUE,
    expires_at DATETIME NOT NULL,
    revoked TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_auth_session_user FOREIGN KEY (user_id) REFERENCES sys_user(id) ON DELETE CASCADE,
    INDEX idx_auth_session_user_expiry (user_id, expires_at, revoked)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS operation_log (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    actor_id BIGINT NULL,
    action VARCHAR(80) NOT NULL,
    entity_type VARCHAR(80) NOT NULL,
    entity_id BIGINT NULL,
    details JSON NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_operation_log_actor FOREIGN KEY (actor_id) REFERENCES sys_user(id) ON DELETE SET NULL,
    INDEX idx_operation_log_actor_time (actor_id, created_at)
) ENGINE=InnoDB;

INSERT IGNORE INTO sys_role (id, code, name) VALUES
    (1, 'admin', 'Administrator'),
    (2, 'teacher', 'Teacher'),
    (3, 'student', 'Student');

INSERT IGNORE INTO department (id, code, name) VALUES
    (1, 'CS', 'Computer Science'),
    (2, 'BUS', 'Business'),
    (3, 'ART', 'Arts and Humanities');

INSERT IGNORE INTO department (code, name) VALUES
    ('DATA', 'Data Science'),
    ('SCI', 'Natural Sciences'),
    ('LANG', 'Languages');

INSERT IGNORE INTO course_category (id, code, name) VALUES
    (1, 'COMPUTING', 'Computing'),
    (2, 'BUSINESS', 'Business'),
    (3, 'GENERAL', 'General Studies');

INSERT IGNORE INTO course_category (code, name) VALUES
    ('DATA', 'Data Science'),
    ('DESIGN', 'Design'),
    ('SCIENCE', 'Science'),
    ('LANGUAGE', 'Languages');

INSERT IGNORE INTO sys_user (
    id, role_id, username, password_hash, nickname, email, status
) VALUES
    (
        1,
        1,
        'admin',
        'pbkdf2$sha256$600000$study-admin-seed$VM33Vo5GK6Dh/+vHDBj/Hy80M/djVY1mek+ZJw30F1k=',
        'System Admin',
        'admin@study.local',
        'active'
    ),
    (
        2,
        2,
        'teacher01',
        'pbkdf2$sha256$600000$study-teacher-01$/hwaU4Y+Tcf83KbmZE/fSQOsMY+BN43jRnh5nVwvGFw=',
        'Alex Morgan',
        'alex.morgan@study.local',
        'active'
    ),
    (
        3,
        2,
        'teacher02',
        'pbkdf2$sha256$600000$study-teacher-02$Pnn2UuHi0w+EHqt6FE+spR3fBMRJ6hnPP1BxQFMvHp8=',
        'Taylor Lee',
        'taylor.lee@study.local',
        'active'
    ),
    (
        4,
        3,
        'student01',
        'pbkdf2$sha256$600000$study-student-01$vhJ6UBTzSC3ei1RVEnWKDMQElWjmea3vx9RJkTJPmQE=',
        'Jordan Smith',
        'jordan.smith@study.local',
        'active'
    ),
    (
        5,
        3,
        'student02',
        'pbkdf2$sha256$600000$study-student-02$eUVL95XWAag77qshJpKp+VsvmbYsulLujOt3AA3D1HM=',
        'Casey Brown',
        'casey.brown@study.local',
        'active'
    );

INSERT IGNORE INTO sys_user (role_id, username, password_hash, nickname, email, status) VALUES
    (
        2,
        'demo_teacher03',
        'pbkdf2$sha256$600000$t8QOabFo6CEWYY_F3fXRIk8U$SmRhlaYfFeyVS5CM5CL2/GZbd+ZqehXd97bcUO3tcts=',
        'Harper Chen',
        'harper.chen@study.local',
        'active'
    ),
    (
        2,
        'demo_teacher04',
        'pbkdf2$sha256$600000$V3WHJy1KUuI3PkHMhT4h0YgG$NxseD5TU1zTZgzMVHTf0iQpRUULgBgMBRoWV3dluU54=',
        'Morgan Patel',
        'morgan.patel@study.local',
        'active'
    ),
    (
        3,
        'demo_student03',
        'pbkdf2$sha256$600000$Z7fwL-68zgRxWY88YhcncSFQ$uj0ITwTGAz+4s6899jTdv2/a/vDVvrLTvewhra4HRI0=',
        'Riley Wilson',
        'riley.wilson@study.local',
        'active'
    ),
    (
        3,
        'demo_student04',
        'pbkdf2$sha256$600000$iCKe1oUCVpy6Zvyuy1_zTgIm$j3pBNbYOIuswXOi31xh/xCXhAVuDlJTizCp0OhQzFVQ=',
        'Avery Johnson',
        'avery.johnson@study.local',
        'active'
    ),
    (
        3,
        'demo_student05',
        'pbkdf2$sha256$600000$iNKlKk5_W27BRGTxVFDFP-jB$i3K6lnUFvXmV2EsvS3xuDtmjP+VX2TCBKz4/kHMQh3E=',
        'Jamie Kim',
        'jamie.kim@study.local',
        'active'
    ),
    (
        3,
        'demo_student06',
        'pbkdf2$sha256$600000$usbv9bgaslm3fajL-gDU1AHK$MANBY6ZC11OoC/Bn7icOho7J09pQTztV5Cb3Rd/0BJ0=',
        'Sam Rivera',
        'sam.rivera@study.local',
        'active'
    ),
    (
        3,
        'demo_student07',
        'pbkdf2$sha256$600000$T0XmukzLlieCWOGdWSQSxccL$BHET9c0+CJcu0Y/B2+Ci8SCtMA5JRDqFwDavKh8xyII=',
        'Drew Park',
        'drew.park@study.local',
        'active'
    ),
    (
        3,
        'demo_student08',
        'pbkdf2$sha256$600000$OA0QHgzdqjt58RwwHECpQ-Xg$7uat51mYTz/0B0Ka42Bjt4G4dqeo9gL+Np4Q8+GUWu0=',
        'Quinn Brooks',
        'quinn.brooks@study.local',
        'active'
    ),
    (
        3,
        'demo_student09',
        'pbkdf2$sha256$600000$9YzPJZxw1g5YP-t2l4oXEhAT$YLn0XuIQfep8Ws5o+vNZf7JfwYx+ewpDtfSjYWhifQE=',
        'Taylor Nguyen',
        'taylor.nguyen@study.local',
        'active'
    ),
    (
        3,
        'demo_student10',
        'pbkdf2$sha256$600000$c_N2u_F_RdYFx5KFNcWhTgwL$CLb9RdjEWFwgFq0jIOCWocqhec4dlRmNHBX6ONBChpA=',
        'Alexis Green',
        'alexis.green@study.local',
        'active'
    ),
    (
        3,
        'demo_student11',
        'pbkdf2$sha256$600000$MZ3-ChYYgIs2k437CqjkMgYh$g/9yzphB/G0d0sBZ0SIlnG9IRx/0vWpIycFO/6/tXLc=',
        'Robin Ellis',
        'robin.ellis@study.local',
        'active'
    ),
    (
        3,
        'demo_student12',
        'pbkdf2$sha256$600000$gXE5-msh9QmvCBXhDFPSS6G0$HqHZP+cyHVjRTl+wg5l+crLH6rw4rkinW4lE7om4JxY=',
        'Cameron Reed',
        'cameron.reed@study.local',
        'active'
    );

INSERT IGNORE INTO admin_profile (user_id, staff_no) VALUES (1, 'ADM-0001');
INSERT IGNORE INTO teacher_profile (user_id, teacher_no, department_id, title) VALUES
    (2, 'T-0001', 1, 'Associate Professor'),
    (3, 'T-0002', 2, 'Lecturer');
INSERT IGNORE INTO student_profile (user_id, student_no, department_id, major, grade_level) VALUES
    (4, 'S-0001', 1, 'Software Engineering', '2024'),
    (5, 'S-0002', 2, 'Business Analytics', '2024');

INSERT IGNORE INTO teacher_profile (user_id, teacher_no, department_id, title)
SELECT u.id, seed.teacher_no, d.id, seed.title
FROM (
    SELECT 'demo_teacher03' AS username, 'T-0003' AS teacher_no,
           'DATA' AS department_code, 'Assistant Professor' AS title
    UNION ALL
    SELECT 'demo_teacher04', 'T-0004', 'LANG', 'Senior Lecturer'
) AS seed
JOIN sys_user u ON u.username = seed.username
JOIN sys_role r ON r.id = u.role_id AND r.code = 'teacher'
JOIN department d ON d.code = seed.department_code;

INSERT IGNORE INTO student_profile (user_id, student_no, department_id, major, grade_level)
SELECT u.id, seed.student_no, d.id, seed.major, seed.grade_level
FROM (
    SELECT 'demo_student03' AS username, 'S-0003' AS student_no,
           'CS' AS department_code, 'Software Engineering' AS major, '2025' AS grade_level
    UNION ALL
    SELECT 'demo_student04', 'S-0004', 'BUS', 'Marketing', '2024'
    UNION ALL
    SELECT 'demo_student05', 'S-0005', 'DATA', 'Data Science', '2025'
    UNION ALL
    SELECT 'demo_student06', 'S-0006', 'ART', 'Graphic Design', '2024'
    UNION ALL
    SELECT 'demo_student07', 'S-0007', 'SCI', 'Environmental Science', '2025'
    UNION ALL
    SELECT 'demo_student08', 'S-0008', 'LANG', 'English Studies', '2024'
    UNION ALL
    SELECT 'demo_student09', 'S-0009', 'CS', 'Artificial Intelligence', '2025'
    UNION ALL
    SELECT 'demo_student10', 'S-0010', 'BUS', 'Finance', '2024'
    UNION ALL
    SELECT 'demo_student11', 'S-0011', 'DATA', 'Applied Statistics', '2025'
    UNION ALL
    SELECT 'demo_student12', 'S-0012', 'ART', 'Media Design', '2024'
) AS seed
JOIN sys_user u ON u.username = seed.username
JOIN sys_role r ON r.id = u.role_id AND r.code = 'student'
JOIN department d ON d.code = seed.department_code;

INSERT IGNORE INTO course (
    id, code, title, description, category_id, teacher_id, credits,
    capacity, term, status, created_by
) VALUES
    (
        1, 'CS101', 'Introduction to Programming',
        'Programming fundamentals and problem solving.',
        1, 2, 3.0, 40, 'Fall 2026', 'active', 1
    ),
    (
        2, 'CS205', 'Database Systems',
        'Relational modeling, SQL, and database design.',
        1, 2, 3.0, 36, 'Fall 2026', 'active', 1
    ),
    (
        3, 'BUS110', 'Business Communication',
        'Professional written and oral communication.',
        2, 3, 2.0, 30, 'Fall 2026', 'active', 1
    );

INSERT IGNORE INTO course (
    code, title, description, category_id, teacher_id, credits,
    capacity, term, status, created_by
)
SELECT seed.code, seed.title, seed.description, category.id, teacher.id,
       seed.credits, seed.capacity, seed.term, seed.status, admin.id
FROM (
    SELECT 'DEMO-CS220' AS code, 'Software Testing' AS title,
           'Test planning, test design, and reliable software delivery.' AS description,
           'COMPUTING' AS category_code, 'teacher01' AS teacher_username,
           3.0 AS credits, 36 AS capacity, 'Fall 2026' AS term, 'active' AS status
    UNION ALL
    SELECT 'DEMO-CS240', 'Web Application Development',
           'Modern web application architecture and implementation.',
           'COMPUTING', 'teacher01', 3.0, 36, 'Fall 2026', 'active'
    UNION ALL
    SELECT 'DEMO-CS310', 'Data Visualization',
           'Visual analysis and communication with data.',
           'DATA', 'demo_teacher03', 3.0, 32, 'Fall 2026', 'active'
    UNION ALL
    SELECT 'DEMO-BUS210', 'Marketing Analytics',
           'Customer data, campaign measurement, and market insight.',
           'BUSINESS', 'teacher02', 3.0, 35, 'Fall 2026', 'active'
    UNION ALL
    SELECT 'DEMO-BUS220', 'Financial Literacy',
           'Personal finance, budgeting, and financial decision-making.',
           'BUSINESS', 'teacher02', 2.0, 40, 'Fall 2026', 'active'
    UNION ALL
    SELECT 'DEMO-GEN120', 'Critical Thinking',
           'Reasoning, evidence evaluation, and structured argument.',
           'GENERAL', 'teacher01', 2.0, 40, 'Fall 2026', 'active'
    UNION ALL
    SELECT 'DEMO-LANG201', 'Academic Writing',
           'Research-based writing, citation, and revision practice.',
           'LANGUAGE', 'demo_teacher04', 3.0, 30, 'Fall 2026', 'active'
    UNION ALL
    SELECT 'DEMO-DES101', 'Human-Centered Design',
           'User research, interaction design, and prototype testing.',
           'DESIGN', 'demo_teacher03', 3.0, 28, 'Fall 2026', 'active'
    UNION ALL
    SELECT 'DEMO-DES215', 'Visual Communication',
           'Composition, typography, and visual storytelling.',
           'DESIGN', 'demo_teacher03', 3.0, 28, 'Fall 2026', 'active'
    UNION ALL
    SELECT 'DEMO-SCI101', 'Applied Statistics',
           'Statistical reasoning, probability, and data interpretation.',
           'SCIENCE', 'demo_teacher04', 3.0, 36, 'Fall 2026', 'active'
    UNION ALL
    SELECT 'DEMO-SCI210', 'Environmental Systems',
           'Ecosystems, climate systems, and sustainable practice.',
           'SCIENCE', 'demo_teacher04', 3.0, 32, 'Fall 2026', 'active'
    UNION ALL
    SELECT 'DEMO-LANG110', 'English for Academic Study',
           'Academic reading, discussion, and presentation skills.',
           'LANGUAGE', 'demo_teacher04', 2.0, 30, 'Fall 2026', 'active'
    UNION ALL
    SELECT 'DEMO-CS330', 'Software Project Management',
           'Planning, collaboration, delivery, and project review.',
           'COMPUTING', 'demo_teacher03', 3.0, 32, 'Spring 2027', 'active'
    UNION ALL
    SELECT 'DEMO-BUS310', 'Entrepreneurship',
           'Opportunity discovery, business models, and venture planning.',
           'BUSINESS', 'teacher02', 3.0, 30, 'Spring 2027', 'active'
    UNION ALL
    SELECT 'DEMO-GEN250', 'Research Methods',
           'Research questions, study design, and evidence-based reporting.',
           'GENERAL', 'teacher01', 3.0, 32, 'Spring 2027', 'active'
    UNION ALL
    SELECT 'DEMO-BUS399', 'Strategic Management',
           'Strategy frameworks and organizational decision-making.',
           'BUSINESS', 'teacher02', 3.0, 30, 'Spring 2027', 'inactive'
) AS seed
JOIN course_category category ON category.code = seed.category_code
JOIN sys_user teacher ON teacher.username = seed.teacher_username
JOIN sys_role teacher_role ON teacher_role.id = teacher.role_id AND teacher_role.code = 'teacher'
JOIN sys_user admin ON admin.username = 'admin'
JOIN sys_role admin_role ON admin_role.id = admin.role_id AND admin_role.code = 'admin';

INSERT IGNORE INTO course_schedule (id, course_id, weekday, start_time, end_time, room) VALUES
    (1, 1, 1, '09:00:00', '10:30:00', 'Room A201'),
    (2, 2, 3, '13:00:00', '14:30:00', 'Lab B104'),
    (3, 3, 5, '10:00:00', '11:30:00', 'Room C302');

INSERT IGNORE INTO course_schedule (course_id, weekday, start_time, end_time, room)
SELECT course.id, schedule.weekday, schedule.start_time, schedule.end_time, schedule.room
FROM (
    SELECT 'DEMO-CS220' AS course_code, 2 AS weekday,
           '09:00:00' AS start_time, '10:30:00' AS end_time, 'Room A203' AS room
    UNION ALL
    SELECT 'DEMO-CS240', 4, '13:00:00', '14:30:00', 'Lab B102'
    UNION ALL
    SELECT 'DEMO-CS310', 1, '14:00:00', '15:30:00', 'Lab D201'
    UNION ALL
    SELECT 'DEMO-BUS210', 2, '11:00:00', '12:30:00', 'Room C204'
    UNION ALL
    SELECT 'DEMO-BUS220', 4, '09:00:00', '10:00:00', 'Room C208'
    UNION ALL
    SELECT 'DEMO-GEN120', 5, '13:00:00', '14:00:00', 'Room A105'
    UNION ALL
    SELECT 'DEMO-LANG201', 3, '10:00:00', '11:30:00', 'Room E102'
    UNION ALL
    SELECT 'DEMO-DES101', 2, '15:00:00', '16:30:00', 'Studio D101'
    UNION ALL
    SELECT 'DEMO-DES215', 4, '15:00:00', '16:30:00', 'Studio D103'
    UNION ALL
    SELECT 'DEMO-SCI101', 1, '10:00:00', '11:30:00', 'Room F201'
    UNION ALL
    SELECT 'DEMO-SCI210', 3, '14:00:00', '15:30:00', 'Room F204'
    UNION ALL
    SELECT 'DEMO-LANG110', 5, '09:00:00', '10:00:00', 'Room E104'
    UNION ALL
    SELECT 'DEMO-CS330', 2, '13:00:00', '14:30:00', 'Lab B106'
    UNION ALL
    SELECT 'DEMO-BUS310', 3, '09:00:00', '10:30:00', 'Room C210'
    UNION ALL
    SELECT 'DEMO-GEN250', 5, '14:00:00', '15:30:00', 'Room A108'
    UNION ALL
    SELECT 'DEMO-BUS399', 4, '11:00:00', '12:30:00', 'Room C212'
) AS schedule
JOIN course ON course.code = schedule.course_code
WHERE NOT EXISTS (
    SELECT 1
    FROM course_schedule existing_schedule
    WHERE existing_schedule.course_id = course.id
      AND existing_schedule.weekday = schedule.weekday
);

INSERT IGNORE INTO enrollment (id, student_id, course_id, status) VALUES
    (1, 4, 1, 'enrolled'),
    (2, 4, 2, 'enrolled'),
    (3, 5, 3, 'enrolled');

INSERT IGNORE INTO enrollment (student_id, course_id, status, enrolled_at, dropped_at)
SELECT student.id, course.id, seed.enrollment_status, seed.enrolled_at, seed.dropped_at
FROM (
    SELECT 'student01' AS username, 'DEMO-CS220' AS course_code,
           'enrolled' AS enrollment_status, '2026-08-26 09:15:00' AS enrolled_at,
           NULL AS dropped_at
    UNION ALL
    SELECT 'student01', 'DEMO-CS240', 'enrolled', '2026-08-27 10:20:00', NULL
    UNION ALL
    SELECT 'student01', 'DEMO-CS310', 'enrolled', '2026-08-29 08:50:00', NULL
    UNION ALL
    SELECT 'student01', 'DEMO-GEN120', 'enrolled', '2026-09-01 13:10:00', NULL
    UNION ALL
    SELECT 'student01', 'DEMO-DES101', 'enrolled', '2026-09-03 11:25:00', NULL
    UNION ALL
    SELECT 'student01', 'DEMO-SCI101', 'enrolled', '2026-09-05 09:40:00', NULL
    UNION ALL
    SELECT 'student01', 'DEMO-LANG110', 'enrolled', '2026-09-08 14:05:00', NULL
    UNION ALL
    SELECT 'student01', 'DEMO-CS330', 'enrolled', '2026-09-10 10:30:00', NULL
    UNION ALL
    SELECT 'student01', 'DEMO-BUS310', 'enrolled', '2026-09-12 15:20:00', NULL
    UNION ALL
    SELECT 'student02', 'DEMO-CS220', 'enrolled', '2026-09-02 09:05:00', NULL
    UNION ALL
    SELECT 'student02', 'DEMO-BUS210', 'enrolled', '2026-09-04 11:10:00', NULL
    UNION ALL
    SELECT 'student02', 'DEMO-BUS220', 'enrolled', '2026-09-06 13:45:00', NULL
    UNION ALL
    SELECT 'student02', 'DEMO-LANG201', 'enrolled', '2026-09-09 10:15:00', NULL
    UNION ALL
    SELECT 'student02', 'DEMO-DES215', 'enrolled', '2026-09-11 14:35:00', NULL
    UNION ALL
    SELECT 'student02', 'DEMO-SCI210', 'enrolled', '2026-09-14 08:55:00', NULL
    UNION ALL
    SELECT 'demo_student03', 'CS101', 'enrolled', '2026-08-28 09:10:00', NULL
    UNION ALL
    SELECT 'demo_student03', 'DEMO-CS310', 'enrolled', '2026-08-30 10:05:00', NULL
    UNION ALL
    SELECT 'demo_student03', 'DEMO-GEN120', 'enrolled', '2026-09-02 12:30:00', NULL
    UNION ALL
    SELECT 'demo_student03', 'DEMO-SCI101', 'enrolled', '2026-09-06 09:25:00', NULL
    UNION ALL
    SELECT 'demo_student03', 'DEMO-GEN250', 'enrolled', '2026-10-01 14:10:00', NULL
    UNION ALL
    SELECT 'demo_student04', 'BUS110', 'enrolled', '2026-08-27 11:35:00', NULL
    UNION ALL
    SELECT 'demo_student04', 'DEMO-BUS210', 'enrolled', '2026-09-03 10:50:00', NULL
    UNION ALL
    SELECT 'demo_student04', 'DEMO-BUS220', 'enrolled', '2026-09-07 13:20:00', NULL
    UNION ALL
    SELECT 'demo_student04', 'DEMO-BUS310', 'enrolled', '2026-09-15 15:10:00', NULL
    UNION ALL
    SELECT 'demo_student05', 'DEMO-CS220', 'enrolled', '2026-08-29 09:35:00', NULL
    UNION ALL
    SELECT 'demo_student05', 'DEMO-CS310', 'enrolled', '2026-09-04 12:15:00', NULL
    UNION ALL
    SELECT 'demo_student05', 'DEMO-SCI101', 'enrolled', '2026-09-08 10:40:00', NULL
    UNION ALL
    SELECT 'demo_student05', 'DEMO-SCI210', 'enrolled', '2026-09-16 08:45:00', NULL
    UNION ALL
    SELECT 'demo_student06', 'DEMO-DES101', 'enrolled', '2026-08-30 14:20:00', NULL
    UNION ALL
    SELECT 'demo_student06', 'DEMO-DES215', 'enrolled', '2026-09-05 15:05:00', NULL
    UNION ALL
    SELECT 'demo_student06', 'DEMO-LANG110', 'enrolled', '2026-09-12 09:50:00', NULL
    UNION ALL
    SELECT 'demo_student07', 'DEMO-GEN120', 'enrolled', '2026-08-31 13:15:00', NULL
    UNION ALL
    SELECT 'demo_student07', 'DEMO-SCI210', 'enrolled', '2026-09-07 09:30:00', NULL
    UNION ALL
    SELECT 'demo_student07', 'DEMO-LANG110', 'enrolled', '2026-09-11 11:40:00', NULL
    UNION ALL
    SELECT 'demo_student07', 'DEMO-GEN250', 'enrolled', '2026-10-02 14:25:00', NULL
    UNION ALL
    SELECT 'demo_student08', 'DEMO-LANG201', 'enrolled', '2026-09-01 10:35:00', NULL
    UNION ALL
    SELECT 'demo_student08', 'DEMO-LANG110', 'enrolled', '2026-09-09 09:15:00', NULL
    UNION ALL
    SELECT 'demo_student08', 'DEMO-GEN250', 'enrolled', '2026-10-03 13:40:00', NULL
    UNION ALL
    SELECT 'demo_student09', 'CS101', 'enrolled', '2026-08-26 14:00:00', NULL
    UNION ALL
    SELECT 'demo_student09', 'DEMO-CS220', 'enrolled', '2026-08-31 10:10:00', NULL
    UNION ALL
    SELECT 'demo_student09', 'DEMO-CS240', 'enrolled', '2026-09-05 13:25:00', NULL
    UNION ALL
    SELECT 'demo_student09', 'DEMO-CS310', 'enrolled', '2026-09-09 15:15:00', NULL
    UNION ALL
    SELECT 'demo_student09', 'DEMO-CS330', 'enrolled', '2026-10-04 09:45:00', NULL
    UNION ALL
    SELECT 'demo_student10', 'BUS110', 'enrolled', '2026-08-30 11:05:00', NULL
    UNION ALL
    SELECT 'demo_student10', 'DEMO-BUS210', 'enrolled', '2026-09-06 10:25:00', NULL
    UNION ALL
    SELECT 'demo_student10', 'DEMO-BUS220', 'enrolled', '2026-09-10 12:55:00', NULL
    UNION ALL
    SELECT 'demo_student10', 'DEMO-BUS310', 'enrolled', '2026-10-05 15:35:00', NULL
    UNION ALL
    SELECT 'demo_student11', 'DEMO-CS310', 'enrolled', '2026-09-01 08:45:00', NULL
    UNION ALL
    SELECT 'demo_student11', 'DEMO-SCI101', 'enrolled', '2026-09-10 09:20:00', NULL
    UNION ALL
    SELECT 'demo_student11', 'DEMO-SCI210', 'enrolled', '2026-09-15 14:10:00', NULL
    UNION ALL
    SELECT 'demo_student11', 'DEMO-GEN250', 'enrolled', '2026-10-06 11:30:00', NULL
    UNION ALL
    SELECT 'demo_student12', 'DEMO-DES101', 'enrolled', '2026-09-03 13:50:00', NULL
    UNION ALL
    SELECT 'demo_student12', 'DEMO-DES215', 'enrolled', '2026-09-12 10:05:00', NULL
    UNION ALL
    SELECT 'demo_student12', 'DEMO-LANG110', 'enrolled', '2026-10-07 09:55:00', NULL
    UNION ALL
    SELECT 'demo_student03', 'DEMO-BUS220', 'dropped',
           '2026-09-18 10:00:00', '2026-09-21 10:00:00'
) AS seed
JOIN sys_user student ON student.username = seed.username
JOIN sys_role student_role ON student_role.id = student.role_id AND student_role.code = 'student'
JOIN course ON course.code = seed.course_code;

INSERT IGNORE INTO grade_record (id, enrollment_id, score, letter_grade, remarks, graded_by) VALUES
    (1, 1, 88.00, 'B+', 'Strong work on the final project.', 2),
    (2, 2, 92.50, 'A-', 'Consistent performance.', 2);

INSERT IGNORE INTO grade_record (
    enrollment_id, score, letter_grade, remarks, graded_by, updated_at
)
SELECT enrollment.id, seed.score, seed.letter_grade, seed.remarks, teacher.id, seed.updated_at
FROM (
    SELECT 'student01' AS username, 'DEMO-CS220' AS course_code,
           86.00 AS score, 'B' AS letter_grade,
           'Clear test cases and a well-organized test plan.' AS remarks,
           'teacher01' AS teacher_username, '2026-10-21 10:00:00' AS updated_at
    UNION ALL
    SELECT 'student01', 'DEMO-CS240', 79.00, 'C',
           'Good implementation with room to improve accessibility.',
           'teacher01', '2026-10-22 11:15:00'
    UNION ALL
    SELECT 'student01', 'DEMO-CS310', 93.00, 'A',
           'Excellent use of visual hierarchy and clear chart labels.',
           'demo_teacher03', '2026-10-24 14:30:00'
    UNION ALL
    SELECT 'student01', 'DEMO-GEN120', 72.00, 'C',
           'Reasoning is sound. Add more supporting evidence.',
           'teacher01', '2026-10-26 09:45:00'
    UNION ALL
    SELECT 'student01', 'DEMO-DES101', 88.00, 'B',
           'Strong research findings and thoughtful prototype iterations.',
           'demo_teacher03', '2026-10-28 13:00:00'
    UNION ALL
    SELECT 'student01', 'DEMO-SCI101', 95.00, 'A',
           'Accurate analysis and a clear explanation of the results.',
           'demo_teacher04', '2026-10-30 15:20:00'
    UNION ALL
    SELECT 'student01', 'DEMO-LANG110', 57.00, 'F',
           'Review academic vocabulary and practice source summaries.',
           'demo_teacher04', '2026-11-01 10:35:00'
    UNION ALL
    SELECT 'student01', 'DEMO-CS330', 84.00, 'B',
           'Reliable team delivery and clear sprint documentation.',
           'demo_teacher03', '2026-11-04 16:10:00'
    UNION ALL
    SELECT 'student02', 'DEMO-CS220', 78.00, 'C',
           'A solid test plan with some missing edge cases.',
           'teacher01', '2026-10-22 10:15:00'
    UNION ALL
    SELECT 'student02', 'DEMO-BUS210', 67.00, 'D',
           'Recheck the campaign metrics and explain the conclusions.',
           'teacher02', '2026-10-25 12:30:00'
    UNION ALL
    SELECT 'student02', 'DEMO-BUS220', 54.00, 'F',
           'Review the budgeting exercises and resubmit the worksheet.',
           'teacher02', '2026-10-28 09:15:00'
    UNION ALL
    SELECT 'student02', 'DEMO-LANG201', 91.00, 'A',
           'Well-structured argument with consistent citations.',
           'demo_teacher04', '2026-11-02 14:25:00'
    UNION ALL
    SELECT 'student02', 'DEMO-DES215', 86.00, 'B',
           'Strong composition and effective visual storytelling.',
           'demo_teacher03', '2026-11-05 11:40:00'
    UNION ALL
    SELECT 'demo_student03', 'CS101', 88.00, 'B',
           'Good problem decomposition and readable code.',
           'teacher01', '2026-10-20 09:00:00'
    UNION ALL
    SELECT 'demo_student03', 'DEMO-CS310', 76.00, 'C',
           'The analysis is accurate. Improve the chart annotations.',
           'demo_teacher03', '2026-10-24 10:20:00'
    UNION ALL
    SELECT 'demo_student03', 'DEMO-SCI101', 91.00, 'A',
           'Excellent interpretation of the sample data.',
           'demo_teacher04', '2026-10-30 13:15:00'
    UNION ALL
    SELECT 'demo_student03', 'DEMO-GEN250', 83.00, 'B',
           'A focused research question and a clear method section.',
           'teacher01', '2026-11-06 15:00:00'
    UNION ALL
    SELECT 'demo_student04', 'BUS110', 82.00, 'B',
           'Clear presentation and well-supported recommendations.',
           'teacher02', '2026-10-19 11:30:00'
    UNION ALL
    SELECT 'demo_student04', 'DEMO-BUS210', 73.00, 'C',
           'Good campaign summary. Add more detail to the analysis.',
           'teacher02', '2026-10-26 14:10:00'
    UNION ALL
    SELECT 'demo_student04', 'DEMO-BUS220', 64.00, 'D',
           'Review the interest and savings calculations.',
           'teacher02', '2026-10-31 09:35:00'
    UNION ALL
    SELECT 'demo_student05', 'DEMO-CS220', 69.00, 'D',
           'The test suite covers core flows. Add boundary checks.',
           'teacher01', '2026-10-23 10:45:00'
    UNION ALL
    SELECT 'demo_student05', 'DEMO-CS310', 94.00, 'A',
           'Excellent data preparation and visual explanation.',
           'demo_teacher03', '2026-10-29 13:25:00'
    UNION ALL
    SELECT 'demo_student05', 'DEMO-SCI101', 88.00, 'B',
           'Accurate calculations with a clear summary.',
           'demo_teacher04', '2026-11-03 15:10:00'
    UNION ALL
    SELECT 'demo_student06', 'DEMO-DES101', 97.00, 'A',
           'Excellent user research and thoughtful interaction design.',
           'demo_teacher03', '2026-10-25 16:20:00'
    UNION ALL
    SELECT 'demo_student06', 'DEMO-DES215', 84.00, 'B',
           'Strong layout and a consistent visual system.',
           'demo_teacher03', '2026-11-01 11:15:00'
    UNION ALL
    SELECT 'demo_student07', 'DEMO-GEN120', 58.00, 'F',
           'Practice evaluating evidence before drawing conclusions.',
           'teacher01', '2026-10-21 13:40:00'
    UNION ALL
    SELECT 'demo_student07', 'DEMO-SCI210', 81.00, 'B',
           'Good systems analysis and use of course material.',
           'demo_teacher04', '2026-10-30 10:00:00'
    UNION ALL
    SELECT 'demo_student07', 'DEMO-LANG110', 85.00, 'B',
           'Clear delivery and well-organized source notes.',
           'demo_teacher04', '2026-11-03 14:35:00'
    UNION ALL
    SELECT 'demo_student08', 'DEMO-LANG201', 92.00, 'A',
           'A persuasive argument with polished citations.',
           'demo_teacher04', '2026-10-27 09:25:00'
    UNION ALL
    SELECT 'demo_student08', 'DEMO-LANG110', 87.00, 'B',
           'Strong academic discussion and presentation skills.',
           'demo_teacher04', '2026-11-02 12:10:00'
    UNION ALL
    SELECT 'demo_student09', 'CS101', 62.00, 'D',
           'Review loops and function design before the next assignment.',
           'teacher01', '2026-10-20 14:20:00'
    UNION ALL
    SELECT 'demo_student09', 'DEMO-CS220', 71.00, 'C',
           'Add assertions for invalid input and edge cases.',
           'teacher01', '2026-10-25 10:50:00'
    UNION ALL
    SELECT 'demo_student09', 'DEMO-CS240', 77.00, 'C',
           'Good page structure. Improve form feedback and validation.',
           'teacher01', '2026-10-29 15:30:00'
    UNION ALL
    SELECT 'demo_student09', 'DEMO-CS310', 68.00, 'D',
           'Make the comparison easier to read and verify.',
           'demo_teacher03', '2026-11-04 11:20:00'
    UNION ALL
    SELECT 'demo_student10', 'BUS110', 90.00, 'A',
           'Confident delivery and a concise written brief.',
           'teacher02', '2026-10-23 09:40:00'
    UNION ALL
    SELECT 'demo_student10', 'DEMO-BUS210', 89.00, 'B',
           'Strong interpretation of campaign performance.',
           'teacher02', '2026-10-30 13:50:00'
    UNION ALL
    SELECT 'demo_student10', 'DEMO-BUS220', 61.00, 'D',
           'Review the savings and credit practice problems.',
           'teacher02', '2026-11-04 10:30:00'
    UNION ALL
    SELECT 'demo_student11', 'DEMO-CS310', 93.00, 'A',
           'Clear comparison and excellent chart choices.',
           'demo_teacher03', '2026-10-28 14:45:00'
    UNION ALL
    SELECT 'demo_student11', 'DEMO-SCI101', 80.00, 'B',
           'Good statistical method and a clear conclusion.',
           'demo_teacher04', '2026-11-02 09:50:00'
    UNION ALL
    SELECT 'demo_student11', 'DEMO-SCI210', 83.00, 'B',
           'Strong connection between system behavior and evidence.',
           'demo_teacher04', '2026-11-06 13:30:00'
    UNION ALL
    SELECT 'demo_student12', 'DEMO-DES101', 89.00, 'B',
           'Thoughtful prototype and clear research summary.',
           'demo_teacher03', '2026-10-31 15:05:00'
    UNION ALL
    SELECT 'demo_student12', 'DEMO-DES215', 91.00, 'A',
           'Excellent visual hierarchy and presentation quality.',
           'demo_teacher03', '2026-11-07 10:40:00'
) AS seed
JOIN sys_user student ON student.username = seed.username
JOIN sys_role student_role ON student_role.id = student.role_id AND student_role.code = 'student'
JOIN course ON course.code = seed.course_code
JOIN enrollment ON enrollment.student_id = student.id
                AND enrollment.course_id = course.id
                AND enrollment.status = 'enrolled'
JOIN sys_user teacher ON teacher.username = seed.teacher_username
JOIN sys_role teacher_role ON teacher_role.id = teacher.role_id AND teacher_role.code = 'teacher';
