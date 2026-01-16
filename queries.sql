-- Таблица jobs (задачи)
CREATE TABLE jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    property_id VARCHAR(255) NOT NULL,
    status VARCHAR(50) DEFAULT 'QUEUED', -- QUEUED, PROCESSING, CLASSIFIED, FAILED, MANUAL_REVIEW, FATAL_ERROR
    batch_id VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Таблица renders (файлы и результаты анализа)
CREATE TABLE renders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id UUID REFERENCES jobs(id),
    source_image_url TEXT NOT NULL,
    detected_shot_type VARCHAR(50), -- SHOT_01...SHOT_11
    confidence FLOAT,
    generated_prompt TEXT, -- Промпт для следующего этапа
    technical_tags JSONB, -- ["interior", "sunset", "luxury"]
    motion_recommendation VARCHAR(50), -- MOTION_A, MOTION_B и т.д.
    full_analysis JSONB, -- Весь ответ от AI (на случай, если понадобятся другие поля)
    processing_time_sec INTEGER,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Индекс для быстрого поиска по job_id
CREATE INDEX idx_renders_job_id ON renders(job_id);

-- Таблица generation_attempts (история попыток генерации и ретраев)
CREATE TABLE generation_attempts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    render_id UUID REFERENCES renders(id),
    attempt_number INTEGER DEFAULT 1,
    parameters JSONB, -- Параметры генерации (structure_scale, cfg_scale и т.д.)
    qc_verdict VARCHAR(50), -- PASS, FAIL
    failure_reason TEXT,
    nano_banana_response JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);
