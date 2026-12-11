-- © 2026 The MITRE Corporation. All Rights Reserved.

CREATE TABLE "protocols" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    defprotocol TEXT,
    defprotocol_hash TEXT UNIQUE,
    augmented_from INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE queries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        protocol_id INTEGER NOT NULL,
        defgoal TEXT NOT NULL,
        goal_type TEXT,
        shapes TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP, cpsa_analysis TEXT,

        FOREIGN KEY (protocol_id) REFERENCES protocols(id) ON DELETE CASCADE,
        UNIQUE(protocol_id, defgoal)
    );

CREATE TABLE suggestions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        query_id INTEGER NOT NULL,
        modify_protocol TEXT NOT NULL,
        type TEXT NOT NULL,
        rationale TEXT,
        reward REAL,
        score REAL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

        FOREIGN KEY (query_id) REFERENCES queries(id) ON DELETE CASCADE,
        UNIQUE(query_id, modify_protocol)
    );
