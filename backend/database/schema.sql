-- Initial PostgreSQL schema for Internship Aggregator.
-- Run against a new database. Production changes should be managed with Alembic migrations.

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(320) NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE student_profiles (
    user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    full_name VARCHAR(160),
    college_name VARCHAR(200),
    degree VARCHAR(120),
    graduation_year SMALLINT,
    location VARCHAR(160),
    preferred_work_mode VARCHAR(20)
        CHECK (preferred_work_mode IN ('remote', 'hybrid', 'onsite')),
    resume_url TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE skills (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL UNIQUE,
    normalized_name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE student_skills (
    student_id UUID NOT NULL REFERENCES student_profiles(user_id) ON DELETE CASCADE,
    skill_id UUID NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    proficiency VARCHAR(20),
    PRIMARY KEY (student_id, skill_id)
);

CREATE TABLE companies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(200) NOT NULL,
    normalized_name VARCHAR(200) NOT NULL UNIQUE,
    website_url TEXT,
    logo_url TEXT,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE internships (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id UUID REFERENCES companies(id) ON DELETE SET NULL,
    title VARCHAR(250) NOT NULL,
    description TEXT,
    location VARCHAR(200),
    work_mode VARCHAR(20)
        CHECK (work_mode IN ('remote', 'hybrid', 'onsite')),
    internship_type VARCHAR(40) NOT NULL DEFAULT 'internship',
    stipend_min NUMERIC(12, 2),
    stipend_max NUMERIC(12, 2),
    stipend_currency CHAR(3) NOT NULL DEFAULT 'INR',
    duration_text VARCHAR(100),
    application_url TEXT NOT NULL,
    posted_at TIMESTAMPTZ,
    application_deadline TIMESTAMPTZ,
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ,
    status VARCHAR(20) NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'expired', 'closed', 'under_review')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (stipend_min IS NULL OR stipend_max IS NULL OR stipend_min <= stipend_max)
);

CREATE INDEX idx_internships_status_deadline
    ON internships(status, application_deadline);
CREATE INDEX idx_internships_company ON internships(company_id);
CREATE INDEX idx_internships_last_seen ON internships(last_seen_at DESC);

CREATE TABLE internship_skills (
    internship_id UUID NOT NULL REFERENCES internships(id) ON DELETE CASCADE,
    skill_id UUID NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    PRIMARY KEY (internship_id, skill_id)
);

CREATE TABLE sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(160) NOT NULL UNIQUE,
    source_type VARCHAR(40) NOT NULL,
    base_url TEXT,
    terms_url TEXT,
    collection_method VARCHAR(40) NOT NULL,
    permission_status VARCHAR(30) NOT NULL DEFAULT 'needs_review'
        CHECK (permission_status IN ('approved', 'needs_review', 'restricted', 'disabled')),
    is_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    polling_interval_seconds INTEGER,
    last_fetched_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE source_listings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    internship_id UUID REFERENCES internships(id) ON DELETE SET NULL,
    external_id VARCHAR(250),
    source_url TEXT NOT NULL,
    application_url TEXT NOT NULL,
    raw_payload JSONB,
    content_hash CHAR(64),
    source_status VARCHAR(30) NOT NULL DEFAULT 'active',
    source_posted_at TIMESTAMPTZ,
    source_updated_at TIMESTAMPTZ,
    first_fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (source_id, external_id),
    UNIQUE (source_id, source_url)
);

CREATE INDEX idx_source_listings_internship ON source_listings(internship_id);
CREATE INDEX idx_source_listings_last_fetched ON source_listings(last_fetched_at DESC);

CREATE TABLE saved_internships (
    student_id UUID NOT NULL REFERENCES student_profiles(user_id) ON DELETE CASCADE,
    internship_id UUID NOT NULL REFERENCES internships(id) ON DELETE CASCADE,
    saved_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (student_id, internship_id)
);

CREATE TABLE alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL REFERENCES student_profiles(user_id) ON DELETE CASCADE,
    name VARCHAR(120) NOT NULL,
    keywords TEXT[],
    location VARCHAR(160),
    work_mode VARCHAR(20),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL REFERENCES student_profiles(user_id) ON DELETE CASCADE,
    internship_id UUID REFERENCES internships(id) ON DELETE CASCADE,
    alert_id UUID REFERENCES alerts(id) ON DELETE SET NULL,
    channel VARCHAR(20) NOT NULL DEFAULT 'in_app',
    title VARCHAR(200) NOT NULL,
    body TEXT,
    read_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE listing_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    internship_id UUID NOT NULL REFERENCES internships(id) ON DELETE CASCADE,
    reporter_id UUID REFERENCES users(id) ON DELETE SET NULL,
    reason VARCHAR(80) NOT NULL,
    details TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'open',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE source_fetch_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,
    status VARCHAR(20) NOT NULL DEFAULT 'running',
    records_found INTEGER NOT NULL DEFAULT 0,
    records_created INTEGER NOT NULL DEFAULT 0,
    records_updated INTEGER NOT NULL DEFAULT 0,
    error_message TEXT
);

CREATE INDEX idx_source_fetch_logs_source_started
    ON source_fetch_logs(source_id, started_at DESC);
