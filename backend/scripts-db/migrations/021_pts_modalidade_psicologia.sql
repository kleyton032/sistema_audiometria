-- =========================================================================
-- MIGRATION 021: Suporte a múltiplos PTS por modalidade (Individual / Grupo)
-- Escopo inicial: Psicologia (até 2 PTS ativos por paciente/vigência/terapeuta,
-- sendo 1 Individual e 1 em Grupo, com itens de terapia distintos).
--
-- Script IDEMPOTENTE: pode ser executado mais de uma vez sem erro.
-- =========================================================================

SET SQLBLANKLINES ON;

-- -------------------------------------------------------------------------
-- 1. Adiciona a coluna DS_MODALIDADE na tabela FAV_TB_PTS (se ainda não existir)
-- -------------------------------------------------------------------------
DECLARE
    v_cnt NUMBER := 0;
BEGIN
    SELECT COUNT(*)
      INTO v_cnt
      FROM USER_TAB_COLUMNS
     WHERE TABLE_NAME  = 'FAV_TB_PTS'
       AND COLUMN_NAME = 'DS_MODALIDADE';

    IF v_cnt = 0 THEN
        EXECUTE IMMEDIATE 'ALTER TABLE FAV_TB_PTS ADD (DS_MODALIDADE VARCHAR2(20))';
    END IF;
END;
/

-- -------------------------------------------------------------------------
-- 2. Backfill de DS_MODALIDADE nos registros já existentes com base na terapia
--    ('Individual' / '01' -> 'INDIVIDUAL'; demais tipos -> 'GRUPO'; sem terapia -> 'PADRAO')
-- -------------------------------------------------------------------------
UPDATE FAV_TB_PTS p
   SET p.DS_MODALIDADE = NVL(
       (
           SELECT CASE
                      WHEN UPPER(TRIM(t.DS_TIPO_ATENDIMENTO)) IN ('INDIVIDUAL', '01') THEN 'INDIVIDUAL'
                      WHEN TRIM(t.DS_TIPO_ATENDIMENTO) IS NOT NULL THEN 'GRUPO'
                      ELSE 'PADRAO'
                  END
             FROM FAV_TB_PTS_TERAPIA t
            WHERE t.ID_PTS = p.ID_PTS
              AND ROWNUM = 1
       ),
       'PADRAO'
   )
 WHERE p.DS_MODALIDADE IS NULL;

COMMIT;

-- -------------------------------------------------------------------------
-- 3. Substitui o índice único UQ_PTS_PACIENTE_VIG incluindo DS_MODALIDADE
--    Garante no banco que nunca existirão 2 PTS ativos na mesma modalidade
--    para o mesmo (CD_PACIENTE, DS_VIGENCIA, ID_USUARIO).
-- -------------------------------------------------------------------------
DECLARE
    v_idx_cnt NUMBER := 0;
BEGIN
    SELECT COUNT(*)
      INTO v_idx_cnt
      FROM USER_INDEXES
     WHERE INDEX_NAME = 'UQ_PTS_PACIENTE_VIG';

    IF v_idx_cnt > 0 THEN
        EXECUTE IMMEDIATE 'DROP INDEX UQ_PTS_PACIENTE_VIG';
    END IF;
END;
/

CREATE UNIQUE INDEX UQ_PTS_PACIENTE_VIG ON FAV_TB_PTS (
    CASE WHEN FL_ATIVO = 1 THEN CD_PACIENTE ELSE NULL END,
    CASE WHEN FL_ATIVO = 1 THEN DS_VIGENCIA ELSE NULL END,
    CASE WHEN FL_ATIVO = 1 THEN ID_USUARIO ELSE NULL END,
    CASE WHEN FL_ATIVO = 1 THEN NVL(DS_MODALIDADE, 'PADRAO') ELSE NULL END
);
