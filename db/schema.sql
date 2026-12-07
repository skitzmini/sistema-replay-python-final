-- Estrutura do banco de dados do Sistema de Replay (PostgreSQL / Neon).
-- Os vídeos MP4 ficam no disco; aqui ficam apenas os metadados.
-- O script pode ser executado mais de uma vez sem erro.

CREATE TABLE IF NOT EXISTS replays (
    id               BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome_arquivo     VARCHAR(255) NOT NULL UNIQUE,
    caminho_arquivo  TEXT         NOT NULL,
    criado_em        TIMESTAMPTZ  NOT NULL DEFAULT now(),
    duracao_segundos NUMERIC(6, 2) NOT NULL CHECK (duracao_segundos > 0),
    total_frames     INTEGER      NOT NULL CHECK (total_frames > 0),
    fps              NUMERIC(6, 2) NOT NULL CHECK (fps > 0),
    largura          INTEGER      NOT NULL CHECK (largura > 0),
    altura           INTEGER      NOT NULL CHECK (altura > 0),
    codec            VARCHAR(16)  NOT NULL,
    tamanho_bytes    BIGINT       NOT NULL CHECK (tamanho_bytes > 0),
    favorito         BOOLEAN      NOT NULL DEFAULT false
);

-- Bancos criados antes da opção de favoritos recebem a coluna sem perder os dados.
ALTER TABLE replays ADD COLUMN IF NOT EXISTS favorito BOOLEAN NOT NULL DEFAULT false;

CREATE INDEX IF NOT EXISTS idx_replays_criado_em ON replays (criado_em DESC);

-- Contas de usuário. A senha é guardada apenas como hash (werkzeug.security).
CREATE TABLE IF NOT EXISTS usuarios (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email      VARCHAR(254) NOT NULL UNIQUE,
    senha_hash TEXT         NOT NULL,
    criado_em  TIMESTAMPTZ  NOT NULL DEFAULT now()
);
