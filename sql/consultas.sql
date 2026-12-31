-- Consulta 1: quantidade de seções por documento (junção)
SELECT d.doc_id, d.titulo, d.status, COUNT(c.secao) AS total_secoes
FROM documentos d
JOIN chunks c ON c.doc_id = d.doc_id
GROUP BY d.doc_id, d.titulo, d.status
ORDER BY d.doc_id;

-- Consulta 2: documentos por área responsável e status
SELECT area_responsavel, status, COUNT(*) AS total_documentos
FROM documentos
GROUP BY area_responsavel, status
ORDER BY area_responsavel, status;

-- Consulta 3: regra de trabalho remoto, versão revogada e vigente (junção)
SELECT d.doc_id, d.versao, c.status, c.texto
FROM chunks c
JOIN documentos d ON d.doc_id = c.doc_id
WHERE c.secao = 'Regra de trabalho remoto'
ORDER BY d.doc_id;

-- Comparação de partição e qualidade

SELECT doc_id, secao, texto FROM chunks;
SELECT doc_id, secao, texto FROM chunks WHERE status = 'vigente';

SELECT 'documentos' AS tabela, COUNT(*) AS total_registros,
       COUNT(DISTINCT doc_id) AS documentos_distintos
FROM documentos
UNION ALL
SELECT 'chunks', COUNT(*), COUNT(DISTINCT doc_id)
FROM chunks;

SELECT 'documentos' AS tabela,
       COUNT_IF(
         COALESCE(TRIM(doc_id), '') = '' OR
         COALESCE(TRIM(titulo), '') = '' OR
         COALESCE(TRIM(area_responsavel), '') = '' OR
         vigencia_inicio IS NULL OR
         COALESCE(TRIM(versao), '') = '' OR
         COALESCE(TRIM(status), '') = '' OR
         COALESCE(TRIM(arquivo), '') = ''
       ) AS linhas_com_nulo
FROM documentos
UNION ALL
SELECT 'chunks',
       COUNT_IF(
         COALESCE(TRIM(doc_id), '') = '' OR
         COALESCE(TRIM(secao), '') = '' OR
         COALESCE(TRIM(texto), '') = '' OR
         COALESCE(TRIM(status), '') = ''
       )
FROM chunks;

SELECT 'documentos' AS tabela, COUNT(*) AS chaves_duplicadas
FROM (SELECT doc_id FROM documentos GROUP BY doc_id HAVING COUNT(*) > 1) x
UNION ALL
SELECT 'chunks', COUNT(*)
FROM (SELECT doc_id, secao FROM chunks GROUP BY doc_id, secao HAVING COUNT(*) > 1) y;

SELECT table_name, ordinal_position, column_name, data_type
FROM information_schema.columns
WHERE table_schema = 'horizonte_tech_franklin'
  AND table_name IN ('documentos', 'chunks')
ORDER BY table_name, ordinal_position;
