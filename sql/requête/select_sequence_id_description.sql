SELECT nextval(pg_get_serial_sequence('s_fgeol.descriptions', 'id_description'))
FROM generate_series(1, %s)