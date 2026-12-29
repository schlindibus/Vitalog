"""Schema-Migrationen. Nur ans Ende anhaengen, bestehende Eintraege nie aendern (Skill database)."""

MIGRATIONS: list[str] = [
    # 1: Nutzer, Aktivitaeten, Tagesgesundheit
    """
    CREATE TABLE user (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
    );
    INSERT INTO user (id, name) VALUES (1, 'default');

    CREATE TABLE activity (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES user(id),
        source TEXT NOT NULL,
        external_id TEXT NOT NULL,
        sport TEXT NOT NULL,
        name TEXT,
        start_time TEXT NOT NULL,
        duration_s INTEGER,
        distance_m REAL,
        elevation_m REAL,
        avg_hr REAL,
        max_hr REAL,
        merged_into INTEGER REFERENCES activity(id),
        raw_json TEXT,
        updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
        UNIQUE (user_id, source, external_id)
    );
    CREATE INDEX idx_activity_user_start ON activity (user_id, start_time);

    CREATE TABLE daily_health (
        user_id INTEGER NOT NULL REFERENCES user(id),
        date TEXT NOT NULL,
        resting_hr REAL,
        hrv_ms REAL,
        sleep_s INTEGER,
        sleep_score REAL,
        body_battery_max REAL,
        body_battery_min REAL,
        steps INTEGER,
        source TEXT NOT NULL DEFAULT 'garmin',
        PRIMARY KEY (user_id, date)
    );
    """,
    # 2: OAuth-Tokens je Nutzer und Anbieter (Strava rotiert den Refresh-Token)
    """
    CREATE TABLE oauth_token (
        user_id INTEGER NOT NULL REFERENCES user(id),
        provider TEXT NOT NULL,
        access_token TEXT,
        refresh_token TEXT NOT NULL,
        expires_at INTEGER,
        PRIMARY KEY (user_id, provider)
    );
    """,
    # 3: Trainingsplaene und geplante Einheiten
    """
    CREATE TABLE plan (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES user(id),
        name TEXT NOT NULL,
        start_date TEXT NOT NULL,
        end_date TEXT NOT NULL,
        goal TEXT
    );

    CREATE TABLE planned_session (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES user(id),
        plan_id INTEGER NOT NULL REFERENCES plan(id) ON DELETE CASCADE,
        date TEXT NOT NULL,
        sport TEXT NOT NULL,
        duration_s INTEGER,
        distance_m REAL,
        intensity TEXT,
        focus TEXT,
        notes TEXT
    );
    CREATE INDEX idx_planned_session_user_date ON planned_session (user_id, date);
    """,
    # 4: Soll/Ist-Zuordnung. Eine Aktivitaet gehoert zu hoechstens einer geplanten Einheit,
    #    eine Koppeleinheit kann mehrere Aktivitaeten haben.
    """
    CREATE TABLE session_match (
        user_id INTEGER NOT NULL REFERENCES user(id),
        planned_session_id INTEGER NOT NULL REFERENCES planned_session(id) ON DELETE CASCADE,
        activity_id INTEGER NOT NULL UNIQUE REFERENCES activity(id) ON DELETE CASCADE,
        score REAL,
        manual INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (planned_session_id, activity_id)
    );
    """,
]
