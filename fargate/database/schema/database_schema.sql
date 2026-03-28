-- PostgreSQL Database Schema for Abacus Game

-- Students table
CREATE TABLE students (
    student_id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    total_login_time INTEGER DEFAULT 0
);

-- Student progress table
CREATE TABLE student_progress (
    progress_id SERIAL PRIMARY KEY,
    student_id INTEGER REFERENCES students(student_id),
    current_level INTEGER DEFAULT 1,
    total_coins INTEGER DEFAULT 0,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Weekly rankings table
CREATE TABLE weekly_rankings (
    ranking_id SERIAL PRIMARY KEY,
    student_id INTEGER REFERENCES students(student_id),
    week_start DATE,
    week_end DATE,
    weekly_coins INTEGER DEFAULT 0,
    rank_position INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Admin table
CREATE TABLE admins (
    admin_id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP
);

-- Game sessions table
CREATE TABLE game_sessions (
    session_id SERIAL PRIMARY KEY,
    student_id INTEGER REFERENCES students(student_id),
    login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    logout_time TIMESTAMP,
    session_duration INTEGER
);

-- Game results table
CREATE TABLE game_results (
    result_id SERIAL PRIMARY KEY,
    student_id INTEGER REFERENCES students(student_id),
    level_played INTEGER,
    coins_earned INTEGER,
    correct_answers INTEGER,
    total_questions INTEGER,
    played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX idx_students_username ON students(username);
CREATE INDEX idx_student_progress_student_id ON student_progress(student_id);
CREATE INDEX idx_weekly_rankings_student_id ON weekly_rankings(student_id);
CREATE INDEX idx_weekly_rankings_week ON weekly_rankings(week_start, week_end);
CREATE INDEX idx_game_sessions_student_id ON game_sessions(student_id);

-- Insert default admin user
INSERT INTO admins (username, email, password_hash, full_name) 
VALUES ('admin', 'admin@abacusgame.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj/RK.PJ/..G', 'System Administrator');