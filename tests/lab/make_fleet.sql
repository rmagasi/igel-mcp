-- Synthetic fleet for the large-fleet lab test (tests/lab/test_lab_fleet.py).
--
-- ONLY for umsdb_fleet, a copy of a lab UMS database that no UMS uses:
--   sudo -u postgres createdb -O rmlogin umsdb_fleet
--   sudo -u postgres pg_dump -d umsdb | sudo -u postgres psql -q -d umsdb_fleet
--   sudo -u postgres psql -d umsdb_fleet -c "GRANT CONNECT ON DATABASE umsdb_fleet TO mcp_reader"
--   sudo -u postgres psql -d umsdb_fleet -f make_fleet.sql
-- The script stops in any other database. Everything runs in one transaction.
--
-- Copies real rows of the lab UMS with new IDs, so every column has realistic
-- values and the foreign keys hold: device tcid 96 (tc02), profile 95 (Base),
-- directory 92, firmware 89 (UMS 12.15.100 lab). Adjust the IDs for another
-- source database. Result: 6,000 devices, 321 new directories in four levels,
-- 150 profiles assigned at several levels, 120,000 logins.
-- tclogin.loginresult 0 and 1 and logontype 'synthetic' are made up, their
-- real meaning is not documented.

\set ON_ERROR_STOP on
BEGIN;
SELECT current_database() = 'umsdb_fleet' AS right_db \gset
\if :right_db
\else
  \echo 'wrong database, stopping'
  \quit
\endif
SET search_path = rmlogin;

-- INSERT ... SELECT that copies every column of a template row, except the overridden ones
CREATE FUNCTION pg_temp.clone(tbl text, src text, overrides jsonb) RETURNS bigint AS $$
DECLARE q text; n bigint;
BEGIN
  SELECT format('INSERT INTO rmlogin.%I (%s) SELECT %s FROM %s', tbl,
         string_agg(quote_ident(column_name), ', ' ORDER BY ordinal_position),
         string_agg(COALESCE(overrides->>column_name, 's.' || quote_ident(column_name)), ', ' ORDER BY ordinal_position), src)
    INTO q FROM information_schema.columns WHERE table_schema = 'rmlogin' AND table_name = tbl;
  EXECUTE q; GET DIAGNOSTICS n = ROW_COUNT; RETURN n;
END $$ LANGUAGE plpgsql;

-- firmware: two more versions, defaults copied
SELECT pg_temp.clone('firmware', 'firmware s CROSS JOIN (VALUES (90001, ''12.9.0+1''), (90002, ''12.10.2+1'')) v(id, ver) WHERE s.firmwareid = 89',
  '{"firmwareid": "v.id", "version": "v.ver"}') AS firmware;
SELECT pg_temp.clone('defaultvalues', 'defaultvalues s CROSS JOIN (VALUES (90001), (90002)) v(id) WHERE s.firmwareid = 89',
  '{"firmwareid": "v.id"}') AS defaultvalues;

-- directories: Fleet / 20 sites / 10 departments / Kiosk under every second department
SELECT pg_temp.clone('directories', 'directories s WHERE s.dirid = 92', '{"dirid": "1000", "name": "''Fleet''", "memberof": "NULL"}') AS root;
SELECT pg_temp.clone('directories', 'directories s CROSS JOIN generate_series(1, 20) g WHERE s.dirid = 92',
  '{"dirid": "1000 + g", "name": "''Site-'' || lpad(g::text, 2, ''0'')", "memberof": "1000"}') AS sites;
SELECT pg_temp.clone('directories', 'directories s CROSS JOIN generate_series(1, 20) g CROSS JOIN generate_series(1, 10) d WHERE s.dirid = 92',
  '{"dirid": "1100 + (g - 1) * 10 + d", "name": "''Dept-'' || lpad(d::text, 2, ''0'')", "memberof": "1000 + g"}') AS depts;
SELECT pg_temp.clone('directories', 'directories s CROSS JOIN generate_series(1, 200) k WHERE s.dirid = 92 AND k % 2 = 0',
  '{"dirid": "1400 + k", "name": "''Kiosk''", "memberof": "1100 + k"}') AS kiosks;

-- profiles: 150 copies of Base, its settings and instances
SELECT pg_temp.clone('profiles', 'profiles s CROSS JOIN generate_series(0, 149) g WHERE s.profileid = 95',
  '{"profileid": "2000 + g", "name": "''FL-Profile-'' || lpad(g::text, 3, ''0'')"}') AS profiles;
SELECT pg_temp.clone('profilesettings', 'profilesettings s CROSS JOIN generate_series(0, 149) g WHERE s.profileid = 95',
  '{"profileid": "2000 + g"}') AS profilesettings;
SELECT pg_temp.clone('profileinstances', 'profileinstances s CROSS JOIN generate_series(0, 149) g WHERE s.profileid = 95',
  '{"profileid": "2000 + g", "instanceid": "500000 + g * 10 + (s.instanceid % 10)"}') AS profileinstances;
SELECT pg_temp.clone('profileinstancesettings', 'profileinstancesettings s CROSS JOIN generate_series(0, 149) g WHERE s.profileid = 95',
  '{"profileid": "2000 + g", "instanceid": "500000 + g * 10 + (s.instanceid % 10)"}') AS profileinstancesettings;

-- profile assignments: 2 on Fleet, 3 per site, 1 per department
INSERT INTO directoryhasprofile (profileid, dirid) VALUES (2000, 1000), (2001, 1000);
INSERT INTO directoryhasprofile (profileid, dirid) SELECT 2002 + (g - 1) * 3 + p, 1000 + g FROM generate_series(1, 20) g, generate_series(0, 2) p;
INSERT INTO directoryhasprofile (profileid, dirid) SELECT 2062 + (k % 88), 1100 + k FROM generate_series(1, 200) k;

-- 6000 devices, copies of tc02 (tcid 96)
SELECT pg_temp.clone('thinclient', 'thinclient s CROSS JOIN generate_series(1, 6000) g WHERE s.tcid = 96',
  '{"tcid": "20000 + g", "tcname": "''fl-'' || lpad(g::text, 5, ''0'')", "unit_id": "''F1'' || lpad(upper(to_hex(g)), 10, ''0'')",
    "macaddress": "''F1'' || lpad(upper(to_hex(g)), 10, ''0'')", "lastknownip": "''10.20.'' || (g / 250) || ''.'' || (g % 250 + 1)",
    "network_name": "''ITCF1'' || lpad(upper(to_hex(g)), 10, ''0'')",
    "firmwareid": "CASE WHEN g % 10 = 0 THEN 90001 WHEN g % 10 IN (1, 2) THEN 90002 ELSE 89 END"}') AS devices;
SELECT pg_temp.clone('hardware_information', 'hardware_information s CROSS JOIN generate_series(1, 6000) g WHERE s.mac = (SELECT unit_id FROM thinclient WHERE tcid = 96)',
  '{"mac": "''F1'' || lpad(upper(to_hex(g)), 10, ''0'')"}') AS hardware;
SELECT pg_temp.clone('tc_connection_state', 'tc_connection_state s CROSS JOIN generate_series(1, 6000) g WHERE s.unit_id = (SELECT unit_id FROM thinclient WHERE tcid = 96)',
  '{"unit_id": "''F1'' || lpad(upper(to_hex(g)), 10, ''0'')", "current_state": "CASE WHEN g % 7 = 0 THEN ''DISCONNECTED'' ELSE ''CONNECTED'' END",
    "state_update_time": "now()::timestamp - (g % 300) * interval ''1 second''"}') AS conn_state;
SELECT pg_temp.clone('thinclientsettings', 'thinclientsettings s CROSS JOIN generate_series(1, 6000) g WHERE s.tcid = 96', '{"tcid": "20000 + g"}') AS settings;
SELECT pg_temp.clone('thinclient_app_installation', 'thinclient_app_installation s CROSS JOIN generate_series(1, 6000) g WHERE s.tcid = 96', '{"tcid": "20000 + g"}') AS apps;
SELECT pg_temp.clone('tc_license_status_info', 'tc_license_status_info s CROSS JOIN generate_series(1, 6000) g WHERE s.tcid = 96',
  '{"tcid": "20000 + g", "expiration_date": "now()::date + (g % 400)"}') AS licenses;
SELECT pg_temp.clone('networkadapter_information', 'networkadapter_information s CROSS JOIN generate_series(1, 6000) g WHERE s.tcid = 96',
  '{"tcid": "20000 + g", "mac": "''F1'' || lpad(upper(to_hex(g)), 10, ''0'')"}') AS adapters;

-- each device in one department or kiosk, every 10th with one direct profile
INSERT INTO thinclientisindirectory (dirid, tcid)
  SELECT CASE WHEN (g / 200) % 2 = 0 AND (g % 200 + 1) % 2 = 0 THEN 1400 + (g % 200 + 1) ELSE 1100 + (g % 200 + 1) END, 20000 + g
  FROM generate_series(1, 6000) g;
INSERT INTO thinclienthasprofile (profileid, tcid) SELECT 2100 + (g % 50), 20000 + g FROM generate_series(1, 6000) g WHERE g % 10 = 0;

-- 20 logins per device over 30 days
INSERT INTO tclogin (id, username, tcid, unit_id, logintime, logofftime, logontype, loginresult)
  SELECT 1000000 + (g - 1) * 20 + n, 'user' || lpad(((g * 7 + n) % 900)::text, 3, '0'), 20000 + g,
         'F1' || lpad(upper(to_hex(g)), 10, '0'),
         now()::timestamp - (n * 36 + g % 24) * interval '1 hour', now()::timestamp - (n * 36 + g % 24 - 8) * interval '1 hour',
         'synthetic', CASE WHEN n % 15 = 0 THEN 1 ELSE 0 END
  FROM generate_series(1, 6000) g, generate_series(1, 20) n;

ANALYZE;
SELECT (SELECT count(*) FROM thinclient) AS devices, (SELECT count(*) FROM directories) AS dirs,
       (SELECT count(*) FROM profiles) AS profiles, (SELECT count(*) FROM directoryhasprofile) AS dir_assign,
       (SELECT count(*) FROM tclogin) AS logins, (SELECT count(*) FROM defaultvalues) AS defaults;
COMMIT;
