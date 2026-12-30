CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    do_not_call BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS technicians (
    technician_id TEXT PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS visits (
    visit_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(customer_id),
    visit_date DATE NOT NULL,
    status TEXT NOT NULL DEFAULT 'scheduled',

    CHECK (
        status IN (
            'scheduled',
            'confirmed',
            'cancelled',
            'reschedule_requested'
        )
    )
);

CREATE TABLE IF NOT EXISTS waiting_list (
    customer_id TEXT PRIMARY KEY REFERENCES customers(customer_id),
    position INTEGER NOT NULL UNIQUE CHECK (position > 0)
);

CREATE TABLE IF NOT EXISTS call_responses (
    response_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    visit_id TEXT NOT NULL REFERENCES visits(visit_id),
    response TEXT,
    response_type TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (
        response_type IN (
            'confirm',
            'cancel',
            'reschedule',
            'invalid',
            'no_answer',
            'opt_out'
        )
    )
);

CREATE TABLE IF NOT EXISTS final_schedule (
    visit_id TEXT PRIMARY KEY REFERENCES visits(visit_id),
    technician_id TEXT NOT NULL REFERENCES technicians(technician_id),
    visit_date DATE NOT NULL,
    time_slot TIME NOT NULL,

    UNIQUE (technician_id, visit_date, time_slot)
);