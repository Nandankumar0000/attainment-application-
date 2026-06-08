-- VTU Attainment Application Schema
CREATE DATABASE IF NOT EXISTS vtu_attainment CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE vtu_attainment;

CREATE TABLE IF NOT EXISTS faculty (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(100) NOT NULL,
    email      VARCHAR(100) UNIQUE NOT NULL,
    password   VARCHAR(64)  NOT NULL,
    department VARCHAR(100) NOT NULL,
    role       ENUM('faculty','hod','admin') DEFAULT 'faculty',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS courses (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(150) NOT NULL,
    code          VARCHAR(20)  NOT NULL,
    semester      TINYINT      NOT NULL,
    academic_year VARCHAR(20)  NOT NULL,
    department    VARCHAR(100) NOT NULL,
    faculty_id    INT          NOT NULL,
    created_at    TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (faculty_id) REFERENCES faculty(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS course_outcomes (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    course_id   INT         NOT NULL,
    co_number   TINYINT     NOT NULL,
    description TEXT        NOT NULL,
    UNIQUE KEY uq_co (course_id, co_number),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS students (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    course_id INT         NOT NULL,
    usn       VARCHAR(20) NOT NULL,
    name      VARCHAR(100) NOT NULL,
    UNIQUE KEY uq_student (course_id, usn),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS marks (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    student_id     INT            NOT NULL,
    course_id      INT            NOT NULL,
    co_number      TINYINT        NOT NULL,
    exam_type      ENUM('CIE1','CIE2','CIE3','SEE') NOT NULL,
    marks_obtained DECIMAL(5,2)   NOT NULL,
    max_marks      DECIMAL(5,2)   NOT NULL DEFAULT 20,
    UNIQUE KEY uq_marks (student_id, course_id, co_number, exam_type),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (course_id)  REFERENCES courses(id)  ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS co_po_mapping (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    course_id INT        NOT NULL,
    co_number TINYINT    NOT NULL,
    po_pso    VARCHAR(6) NOT NULL,
    level     TINYINT    NOT NULL CHECK (level BETWEEN 1 AND 3),
    UNIQUE KEY uq_mapping (course_id, co_number, po_pso),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

-- Default admin account (password: admin123)
INSERT IGNORE INTO faculty (name,email,password,department,role)
VALUES ('Admin','admin@vtu.ac.in','240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9','CSE','admin');
