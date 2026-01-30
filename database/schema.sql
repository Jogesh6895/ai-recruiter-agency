-- AI Recruiter Agency - Database Schema
-- SQLite database schema for job listings

-- Jobs table for storing job listings
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    company TEXT NOT NULL,
    location TEXT,
    type TEXT,  -- Full-time, Part-time, Contract, Internship
    experience_level TEXT,  -- Entry, Junior, Mid-level, Senior
    salary_range TEXT,
    description TEXT,
    requirements TEXT,  -- JSON array of required skills
    benefits TEXT,  -- JSON array of benefits
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Index for faster queries by experience level
CREATE INDEX IF NOT EXISTS idx_jobs_experience ON jobs(experience_level);

-- Index for faster queries by job type
CREATE INDEX IF NOT EXISTS idx_jobs_type ON jobs(type);

-- Index for faster queries by company
CREATE INDEX IF NOT EXISTS idx_jobs_company ON jobs(company);

-- Index for created_at for sorting
CREATE INDEX IF NOT EXISTS idx_jobs_created ON jobs(created_at DESC);
