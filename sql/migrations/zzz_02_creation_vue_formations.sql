CREATE VIEW s_fgeol.vue_formation AS (SELECT f.*,
    d.notation,d.descr,d.c_fond,d.m_fond,d.j_fond,d.n_fond
FROM s_fgeol.formations f
INNER JOIN s_fgeol.descriptions d
ON f.id_description = d.id_description);