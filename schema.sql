-- Supermarket Management System MySQL Schema

CREATE DATABASE IF NOT EXISTS supermarket;
USE supermarket;

CREATE TABLE IF NOT EXISTS department (
    did INT PRIMARY KEY,
    dept_name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS supplier (
    sid INT PRIMARY KEY,
    sname VARCHAR(100) NOT NULL,
    dept_name VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS employees (
    EMPLOYEE_ID INT PRIMARY KEY,
    employee_name VARCHAR(100) NOT NULL,
    DEPARTMENT VARCHAR(100) NOT NULL,
    ADDRESS VARCHAR(255),
    dob DATE,
    EMPLOYEE_SALARY DECIMAL(10, 2) NOT NULL,
    join_date DATE,
    EMPLOYEE_END_DATE DATE
);

CREATE TABLE IF NOT EXISTS customer (
    cid INT PRIMARY KEY,
    cname VARCHAR(100) NOT NULL,
    cjoindate DATE,
    money_spent DECIMAL(12, 2) NOT NULL DEFAULT 0,
    caddress VARCHAR(255),
    phone VARCHAR(20),
    employee_id INT
);

CREATE TABLE IF NOT EXISTS product (
    pid INT PRIMARY KEY,
    pname VARCHAR(100) NOT NULL,
    product_type VARCHAR(100) NOT NULL,
    mrp DECIMAL(10, 2) NOT NULL,
    cp DECIMAL(10, 2) NOT NULL,
    supplier_id INT
);

CREATE TABLE IF NOT EXISTS promo (
    promo_id INT PRIMARY KEY,
    discount INT NOT NULL,
    validity DATE,
    dept INT,
    CONSTRAINT fk_promo_dept FOREIGN KEY (dept) REFERENCES department(did)
);

INSERT IGNORE INTO department (did, dept_name) VALUES
    (1, 'stationary'),
    (2, 'grocery'),
    (3, 'fruits'),
    (4, 'vegetables'),
    (5, 'frozen department'),
    (6, 'clothes'),
    (7, 'kid section'),
    (8, 'household');

INSERT IGNORE INTO supplier (sid, sname, dept_name) VALUES
    (1, 'Kumar', 'stationary'),
    (2, 'Gowda', 'grocery'),
    (3, 'Pandey', 'clothes'),
    (4, 'Sharma', 'fruits'),
    (5, 'Thakur', 'vegetables'),
    (6, 'Gokul', 'frozen department'),
    (7, 'Prashanth', 'kid section'),
    (8, 'Sulaiman', 'household');
