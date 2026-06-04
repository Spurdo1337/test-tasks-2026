-- This index supports joins and grouping by room_id.
CREATE INDEX IF NOT EXISTS idx_students_room_id
    ON students (room_id);

-- This index can help queries that inspect student sex values.
CREATE INDEX IF NOT EXISTS idx_students_sex
    ON students (sex);

-- This composite index can be useful for reports that group or filter by room and sex together.
CREATE INDEX IF NOT EXISTS idx_students_room_id_sex
    ON students (room_id, sex);
