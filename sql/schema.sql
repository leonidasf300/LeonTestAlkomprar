-- Schema for AI Comprar SAS. Idempotent: safe to run on every start (local Postgres or Supabase).
CREATE EXTENSION IF NOT EXISTS vector;

-- Common Registro contract (docs/diseno/arquitectura.md, section 2) plus derived mes and temporada.
CREATE TABLE IF NOT EXISTS registros (
    id                TEXT PRIMARY KEY,           -- "<fuente>:<hash>"
    fuente            TEXT NOT NULL,              -- amazon2023, web_noticias, ...
    fecha             TIMESTAMPTZ NOT NULL,
    fecha_sintetica   BOOLEAN NOT NULL DEFAULT FALSE,
    canal             TEXT NOT NULL,              -- reseña_producto, noticia, ...
    url               TEXT,
    autor_hash        TEXT NOT NULL,
    titulo            TEXT NOT NULL DEFAULT '',
    texto             TEXT NOT NULL,
    idioma            TEXT NOT NULL,
    rating            SMALLINT CHECK (rating BETWEEN 1 AND 5),
    interacciones     INTEGER,
    compra_verificada BOOLEAN,
    producto_id       TEXT,
    producto_titulo   TEXT,
    marca             TEXT,
    precio            NUMERIC(10, 2),
    categoria_origen  TEXT NOT NULL,
    categoria         TEXT NOT NULL,
    mes               SMALLINT NOT NULL,          -- 1..6 inside the analysis window
    temporada         SMALLINT NOT NULL           -- 1..2
);
CREATE INDEX IF NOT EXISTS registros_mes_idx ON registros (mes);
CREATE INDEX IF NOT EXISTS registros_fuente_idx ON registros (fuente);

-- One row per record and method (llm, pysentimiento, estrellas) so methods can be compared.
CREATE TABLE IF NOT EXISTS enriquecimiento (
    registro_id TEXT NOT NULL REFERENCES registros (id) ON DELETE CASCADE,
    metodo      TEXT NOT NULL,
    sentimiento TEXT CHECK (sentimiento IN ('positivo', 'neutro', 'negativo')),
    confianza   REAL,
    temas       TEXT[] NOT NULL DEFAULT '{}',
    promo       TEXT,                             -- promotion or event mentioned, NULL when none
    resumen     TEXT,
    error       TEXT,                             -- NULL when OK; failed rows hold default values and are excluded from statistics
    creado_en   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (registro_id, metodo)
);

CREATE TABLE IF NOT EXISTS embeddings (
    registro_id TEXT PRIMARY KEY REFERENCES registros (id) ON DELETE CASCADE,
    vector      vector(1024) NOT NULL             -- bge-m3
);
CREATE INDEX IF NOT EXISTS embeddings_vector_hnsw ON embeddings USING hnsw (vector vector_cosine_ops);

-- Usage log: one row per chat question (no personal data; the session id is random per browser tab).
CREATE TABLE IF NOT EXISTS consultas (
    id         BIGSERIAL PRIMARY KEY,
    creada_en  TIMESTAMPTZ NOT NULL DEFAULT now(),
    sesion     TEXT NOT NULL,
    pregunta   TEXT NOT NULL,
    modelo     TEXT,
    intencion  TEXT,
    periodo    TEXT,
    citas      INT,
    suficiente BOOLEAN,
    duracion_s REAL,
    error      TEXT                                -- NULL when the question was answered
);
CREATE INDEX IF NOT EXISTS consultas_creada_idx ON consultas (creada_en);
