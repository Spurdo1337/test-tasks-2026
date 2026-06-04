-- Create the rooms table first because students depend on it.
CREATE TABLE IF NOT EXISTS rooms (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);

-- Create the students table with a foreign key to rooms.
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    birthday DATE NOT NULL,
    room_id INTEGER NOT NULL,
    sex CHAR(1) NOT NULL,
    CONSTRAINT fk_students_room
        FOREIGN KEY (room_id)
        REFERENCES rooms (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    CONSTRAINT chk_students_sex
        CHECK (sex IN ('M', 'F'))
);
