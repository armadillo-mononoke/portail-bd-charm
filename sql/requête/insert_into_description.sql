INSERT INTO s_fgeol.descriptions(carte, code, code_leg,
                                 notation, descr, c_fond,
                                 m_fond, j_fond, n_fond,
                                 nom_symb, c_symb, m_symb,
                                 j_symb, n_symb, rot_symb)
SELECT "CARTE","CODE","CODE_LEG",
    "NOTATION","DESCR","C_FOND",
    "M_FOND","J_FOND","N_FOND",
    "NOM_SYMB","C_SYMB","M_SYMB",
    "J_SYMB","N_SYMB", "ROT_SYMB"
                                 FROM {}
RETURNING id_description,code_leg;