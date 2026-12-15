"""Built-in queries for the PostgreSQL backend.

Tables and joins follow docs/schema-map-ums-12.15.100.md. The connection sets
search_path to the UMS schema, so table names are unqualified. Every query
skips objects in the recycle bin (movedtobin IS NULL).
"""

QUERIES: dict[str, str] = {
    "ums_summary": """
        SELECT (SELECT majorversion::int || '.' || lpad(minorversion::int::text, 2, '0')
                  FROM schemaversion LIMIT 1) AS schema_version,
               (SELECT string_agg(hostname, ', ') FROM rmhost) AS ums_servers,
               (SELECT count(*) FROM thinclient WHERE movedtobin IS NULL) AS devices,
               (SELECT count(*) FROM tc_connection_state cs
                  JOIN thinclient tc ON tc.unit_id = cs.unit_id AND tc.movedtobin IS NULL
                 WHERE cs.current_state = 'CONNECTED') AS devices_connected,
               (SELECT count(*) FROM directories WHERE movedtobin IS NULL AND type = 'tc')
                  AS device_directories,
               (SELECT count(*) FROM profiles WHERE movedtobin IS NULL) AS profiles,
               (SELECT count(*) FROM advanced_search WHERE movedtobin IS NULL AND type = 'view')
                  AS views,
               (SELECT count(*) FROM trustees) AS ums_admin_accounts
    """,
    "list_devices": """
        SELECT tc.tcid, tc.tcname AS name, tc.unit_id, tc.lastknownip AS last_ip,
               f.version AS os_version, hw.devicetype AS device_type,
               cs.current_state AS connection_state, cs.state_update_time AS state_checked_utc,
               d.name AS directory, tc.site, tc.department
        FROM thinclient tc
        JOIN firmware f ON f.firmwareid = tc.firmwareid
        LEFT JOIN hardware_information hw ON hw.mac = tc.macaddress
        LEFT JOIN tc_connection_state cs ON cs.unit_id = tc.unit_id AND cs.type = 'IGEL'
        LEFT JOIN thinclientisindirectory td ON td.tcid = tc.tcid
        LEFT JOIN directories d ON d.dirid = td.dirid
        WHERE tc.movedtobin IS NULL
          AND (%(name)s::text IS NULL OR tc.tcname ILIKE %(name)s::text)
          AND (%(state)s::text IS NULL OR cs.current_state = %(state)s::text)
          AND (%(os_version)s::text IS NULL OR f.version = %(os_version)s::text)
        ORDER BY tc.tcname
    """,
    "find_device": """
        SELECT tc.tcid FROM thinclient tc
        WHERE tc.movedtobin IS NULL
          AND (tc.tcid::text = %(key)s OR lower(tc.tcname) = lower(%(key)s)
               OR upper(tc.unit_id) = upper(replace(replace(%(key)s, ':', ''), '-', ''))
               OR tc.lastknownip = %(key)s)
        ORDER BY tc.tcid
    """,
    "device_core": """
        SELECT tc.tcid, tc.tcname AS name, tc.unit_id, tc.macaddress AS mac,
               tc.lastknownip AS last_ip, tc.network_name, tc.ostype AS os_type,
               f.version AS os_version, f.modelname AS firmware_model, tc.protocol,
               tc.licence_model_name AS license_model, tc.site, tc.department, tc.costcenter,
               tc.tccomment AS comment, tc.assetid, tc.serialnumber, tc.productid,
               tc.lastboottime AS last_boot_utc, tc.total_uptime, tc.total_usagetime,
               cs.current_state AS connection_state, cs.state_update_time AS state_checked_utc,
               cs.reverse_proxy_connection_info AS reverse_proxy,
               hw.devicetype AS device_type, hw.cpu_type, hw.cpu_speed, hw.memorysize AS memory_mb,
               hw.flashsize AS flash_mb, hw.graphicschipset0 AS graphics,
               hw.monitor1_vendor, hw.monitor1_model, hw.monitor1_native_resolution,
               hw.monitor2_vendor, hw.monitor2_model, hw.monitor2_native_resolution,
               hw.bios_vendor, hw.bios_version, hw.bootmode, hw.battery_level
        FROM thinclient tc
        JOIN firmware f ON f.firmwareid = tc.firmwareid
        LEFT JOIN hardware_information hw ON hw.mac = tc.macaddress
        LEFT JOIN tc_connection_state cs ON cs.unit_id = tc.unit_id AND cs.type = 'IGEL'
        WHERE tc.tcid = %(tcid)s
    """,
    "device_directory_path": """
        WITH RECURSIVE up AS (
            SELECT d.dirid, d.name, d.memberof, 0 AS depth
            FROM thinclientisindirectory td JOIN directories d ON d.dirid = td.dirid
            WHERE td.tcid = %(tcid)s
            UNION ALL
            SELECT d.dirid, d.name, d.memberof, up.depth + 1
            FROM up JOIN directories d ON d.dirid = up.memberof
        )
        SELECT string_agg(name, '/' ORDER BY depth DESC) AS directory_path FROM up
    """,
    "device_profiles": """
        WITH RECURSIVE up AS (
            SELECT td.tcid, d.dirid, d.memberof
            FROM thinclientisindirectory td JOIN directories d ON d.dirid = td.dirid
            WHERE td.tcid = %(tcid)s
            UNION ALL
            SELECT up.tcid, d.dirid, d.memberof
            FROM up JOIN directories d ON d.dirid = up.memberof
        )
        SELECT p.profileid, p.name AS profile, 'directory ' || d.name AS assigned_via
        FROM up
        JOIN directoryhasprofile dp ON dp.dirid = up.dirid
        JOIN profiles p ON p.profileid = dp.profileid AND p.movedtobin IS NULL
        JOIN directories d ON d.dirid = up.dirid
        UNION ALL
        SELECT p.profileid, p.name, 'direct'
        FROM thinclienthasprofile tp
        JOIN profiles p ON p.profileid = tp.profileid AND p.movedtobin IS NULL
        WHERE tp.tcid = %(tcid)s
        ORDER BY 2
    """,
    "device_apps": """
        SELECT v.app_name, v.app_version, i.state, i.is_error, i.state_message,
               i.state_date AS state_date_utc
        FROM thinclient_app_installation i
        JOIN app_version v ON v.app_version_id = i.app_version_id
        WHERE i.tcid = %(tcid)s
        ORDER BY v.app_name
    """,
    "device_licenses": """
        SELECT service_id, license_state, license_category, expiration_date, is_unlimited
        FROM tc_license_status_info WHERE tcid = %(tcid)s ORDER BY license_state, service_id
    """,
    "device_network_adapters": """
        SELECT type, mac, name, state FROM networkadapter_information
        WHERE tcid = %(tcid)s ORDER BY type, name
    """,
    "device_attributes": """
        SELECT a.attributename AS attribute, a.attrtype AS type, v.attributevalue AS value
        FROM thinclientattributevalues v JOIN thinclientattributes a ON a.attrid = v.attrid
        WHERE v.tcid = %(tcid)s ORDER BY a.attrorderid
    """,
    "device_settings": """
        SELECT classname, instancenr, pvalue FROM thinclientsettings
        WHERE tcid = %(tcid)s ORDER BY classname, instancenr
    """,
    "directory_tree": """
        WITH RECURSIVE tree AS (
            SELECT dirid, name, memberof, name::text AS path, 0 AS depth
            FROM directories WHERE memberof IS NULL AND type = 'tc' AND movedtobin IS NULL
            UNION ALL
            SELECT d.dirid, d.name, d.memberof, t.path || '/' || d.name, t.depth + 1
            FROM directories d JOIN tree t ON d.memberof = t.dirid
            WHERE d.movedtobin IS NULL
        )
        SELECT t.dirid, t.path, t.depth,
               (SELECT count(*) FROM thinclientisindirectory td
                  JOIN thinclient tc ON tc.tcid = td.tcid AND tc.movedtobin IS NULL
                 WHERE td.dirid = t.dirid) AS devices_direct,
               (SELECT string_agg(p.name, ', ') FROM directoryhasprofile dp
                  JOIN profiles p ON p.profileid = dp.profileid AND p.movedtobin IS NULL
                 WHERE dp.dirid = t.dirid) AS profiles
        FROM tree t ORDER BY t.path
    """,
    "devices_in_directory": """
        WITH RECURSIVE tree AS (
            SELECT dirid FROM directories WHERE dirid = %(dirid)s AND movedtobin IS NULL
            UNION ALL
            SELECT d.dirid FROM directories d JOIN tree t ON d.memberof = t.dirid
            WHERE d.movedtobin IS NULL AND %(recursive)s
        )
        SELECT tc.tcid, tc.tcname AS name, tc.unit_id, d.name AS directory,
               cs.current_state AS connection_state, f.version AS os_version
        FROM thinclient tc
        JOIN thinclientisindirectory td ON td.tcid = tc.tcid
        JOIN tree ON tree.dirid = td.dirid
        JOIN directories d ON d.dirid = td.dirid
        JOIN firmware f ON f.firmwareid = tc.firmwareid
        LEFT JOIN tc_connection_state cs ON cs.unit_id = tc.unit_id AND cs.type = 'IGEL'
        WHERE tc.movedtobin IS NULL
        ORDER BY tc.tcname
    """,
    "list_profiles": """
        SELECT p.profileid, p.name, p.description, al.app_line_name AS based_on_app,
               (SELECT string_agg(d.name, ', ') FROM directoryhasprofile dp
                  JOIN directories d ON d.dirid = dp.dirid WHERE dp.profileid = p.profileid)
                  AS assigned_directories,
               (SELECT count(*) FROM thinclienthasprofile tp WHERE tp.profileid = p.profileid)
                  AS assigned_devices_direct
        FROM profiles p
        LEFT JOIN profile_based_on_app pa ON pa.profileid = p.profileid
        LEFT JOIN app_line al ON al.app_line_id = pa.app_line_id
        WHERE p.movedtobin IS NULL
        ORDER BY p.name
    """,
    "profile_settings": """
        SELECT 'profile' AS level, NULL::int AS instance, classname, pvalue
        FROM profilesettings WHERE profileid = %(profileid)s
        UNION ALL
        SELECT 'instance', instanceid, classname, pvalue
        FROM profileinstancesettings WHERE profileid = %(profileid)s
        ORDER BY 1 DESC, 2, 3
    """,
    "list_views": """
        SELECT a.name, a.description, a.shared, a.username AS owner, q.wql_string AS filter
        FROM advanced_search a
        LEFT JOIN advanced_search_query q ON q.advanced_search_query_id = a.query_id
        WHERE a.movedtobin IS NULL AND a.type = 'view'
        ORDER BY a.name
    """,
    "os_versions": """
        SELECT f.version AS os_version, f.modelname AS firmware_model, count(*) AS devices,
               count(*) FILTER (WHERE cs.current_state = 'CONNECTED') AS connected
        FROM thinclient tc
        JOIN firmware f ON f.firmwareid = tc.firmwareid
        LEFT JOIN tc_connection_state cs ON cs.unit_id = tc.unit_id AND cs.type = 'IGEL'
        WHERE tc.movedtobin IS NULL
        GROUP BY f.version, f.modelname ORDER BY devices DESC
    """,
    "app_overview": """
        SELECT v.app_name, v.app_version, i.state, i.is_error, count(*) AS devices
        FROM thinclient_app_installation i
        JOIN app_version v ON v.app_version_id = i.app_version_id
        JOIN thinclient tc ON tc.tcid = i.tcid AND tc.movedtobin IS NULL
        GROUP BY v.app_name, v.app_version, i.state, i.is_error
        ORDER BY v.app_name, v.app_version
    """,
    "license_overview": """
        SELECT l.service_id, l.license_state, l.license_category, count(*) AS devices,
               min(l.expiration_date) AS first_expiry, max(l.expiration_date) AS last_expiry
        FROM tc_license_status_info l
        JOIN thinclient tc ON tc.tcid = l.tcid AND tc.movedtobin IS NULL
        GROUP BY l.service_id, l.license_state, l.license_category
        ORDER BY l.license_state, l.service_id
    """,
    "licenses_expiring": """
        SELECT tc.tcname AS device, l.service_id, l.license_category, l.expiration_date
        FROM tc_license_status_info l
        JOIN thinclient tc ON tc.tcid = l.tcid AND tc.movedtobin IS NULL
        WHERE l.license_state = 'LICENSED' AND NOT COALESCE(l.is_unlimited, false)
          AND l.expiration_date <= now() + make_interval(days => %(days)s)
        ORDER BY l.expiration_date, tc.tcname
    """,
    "login_history": """
        SELECT tc.tcname AS device, l.username, l.logintime AS login_utc,
               l.logofftime AS logoff_utc, l.logontype AS login_type, l.loginresult AS result
        FROM tclogin l JOIN thinclient tc ON tc.tcid = l.tcid
        WHERE (%(device)s::text IS NULL OR lower(tc.tcname) = lower(%(device)s::text))
          AND (%(user)s::text IS NULL OR l.username ILIKE %(user)s::text)
          AND l.logintime >= now() - make_interval(days => %(days)s)
        ORDER BY l.logintime DESC
    """,
    "effective_assignments": """
        WITH RECURSIVE up AS (
            SELECT d.dirid, d.memberof, 1 AS distance
            FROM thinclientisindirectory td JOIN directories d ON d.dirid = td.dirid
            WHERE td.tcid = %(tcid)s
            UNION ALL
            SELECT d.dirid, d.memberof, up.distance + 1
            FROM up JOIN directories d ON d.dirid = up.memberof
        )
        SELECT p.profileid, p.name, p.is_master_profile, 0 AS distance, 'device' AS via
        FROM thinclienthasprofile tp
        JOIN profiles p ON p.profileid = tp.profileid AND p.movedtobin IS NULL
        WHERE tp.tcid = %(tcid)s
        UNION ALL
        SELECT p.profileid, p.name, p.is_master_profile, up.distance, 'directory ' || d.name
        FROM up
        JOIN directoryhasprofile dp ON dp.dirid = up.dirid
        JOIN profiles p ON p.profileid = dp.profileid AND p.movedtobin IS NULL
        JOIN directories d ON d.dirid = up.dirid
    """,
    "effective_profile_settings": """
        SELECT profileid, classname, instancenr, pvalue, variablesubstitutionactive,
               variableexpression
        FROM profilesettings WHERE profileid = ANY(%(ids)s)
    """,
    "effective_profile_instances": """
        SELECT pi.profileid, pi.instanceid, pi.classname AS instance_class,
               s.classname, s.pvalue
        FROM profileinstances pi
        JOIN profileinstancesettings s ON s.profileid = pi.profileid AND s.instanceid = pi.instanceid
        WHERE pi.profileid = ANY(%(ids)s)
        ORDER BY pi.profileid, pi.instanceid, s.classname
    """,
    "effective_device_instances": """
        SELECT i.instanceid, i.classname AS instance_class, s.classname, s.pvalue
        FROM thinclientinstances i
        JOIN thinclientinstancesettings s ON s.tcid = i.tcid AND s.instanceid = i.instanceid
        WHERE i.tcid = %(tcid)s
        ORDER BY i.instanceid, s.classname
    """,
    "effective_device_profile_instance_values": """
        SELECT classname, instanceid, pvalue FROM tcsettingsforprofileinstances
        WHERE tcid = %(tcid)s ORDER BY instanceid, classname
    """,
    "effective_defaults": """
        SELECT 1 AS pref, classname, instancenr, defaultvalue FROM app_defaultvalues
        WHERE app_version_id IN (SELECT app_version_id FROM thinclient_app_installation
                                 WHERE tcid = %(tcid)s)
          AND classname = ANY(%(classes)s)
        UNION ALL
        SELECT 2, classname, instancenr, defaultvalue FROM defaultvalues
        WHERE firmwareid = (SELECT firmwareid FROM thinclient WHERE tcid = %(tcid)s)
          AND classname = ANY(%(classes)s)
        ORDER BY 1
    """,
    # fleet-wide rows for the device settings report (fleet_settings.py)
    "fleet_device_count": "SELECT count(*) AS n FROM thinclient WHERE movedtobin IS NULL",
    "fleet_device_settings": """
        SELECT s.tcid, tc.tcname AS name, s.classname, s.instancenr, s.pvalue
        FROM thinclientsettings s
        JOIN thinclient tc ON tc.tcid = s.tcid AND tc.movedtobin IS NULL
        ORDER BY s.tcid, s.classname, s.instancenr
    """,
    "fleet_device_dirs": """
        SELECT td.tcid, td.dirid FROM thinclientisindirectory td
        JOIN thinclient tc ON tc.tcid = td.tcid AND tc.movedtobin IS NULL
    """,
    "fleet_direct_profiles": """
        SELECT tp.tcid, p.profileid, p.name, p.is_master_profile
        FROM thinclienthasprofile tp
        JOIN profiles p ON p.profileid = tp.profileid AND p.movedtobin IS NULL
    """,
    "fleet_dirs": """
        SELECT dirid, name, memberof FROM directories
        WHERE movedtobin IS NULL AND type = 'tc'
    """,
    "fleet_dir_profiles": """
        SELECT dp.dirid, p.profileid, p.name, p.is_master_profile
        FROM directoryhasprofile dp
        JOIN profiles p ON p.profileid = dp.profileid AND p.movedtobin IS NULL
    """,
    "fleet_profile_settings": """
        SELECT profileid, classname, instancenr, pvalue FROM profilesettings
        WHERE classname = ANY(%(classes)s)
    """,
    "fleet_device_instances": """
        SELECT i.tcid, i.classname AS instance_class, count(*) AS n
        FROM thinclientinstances i
        JOIN thinclient tc ON tc.tcid = i.tcid AND tc.movedtobin IS NULL
        GROUP BY i.tcid, i.classname
    """,
    "fleet_machine_specific": "SELECT DISTINCT classname FROM machinespecific",
    "fleet_page_versions": """
        SELECT DISTINCT c.app_version_id FROM app_confdlg_info c
        WHERE c.app_version_id IN (SELECT app_version_id FROM thinclient_app_installation)
    """,
    # read with known_raw: pagedesc is a binary column holding JSON text
    "fleet_pages": """
        SELECT app_version_id, pagedesc, translations FROM app_confdlg_info
        WHERE app_version_id = ANY(%(ids)s)
    """,
    # setting finder: where a setting is set (find_setting in server.py)
    "find_profile_settings": """
        SELECT p.profileid, p.name AS profile_name, s.classname, s.instancenr, s.pvalue
        FROM profilesettings s
        JOIN profiles p ON p.profileid = s.profileid AND p.movedtobin IS NULL
        WHERE lower(s.classname) LIKE lower(%(pat)s)
        ORDER BY s.classname, p.profileid
    """,
    "find_profile_instance_settings": """
        SELECT p.profileid, p.name AS profile_name, s.classname, s.instanceid AS instancenr, s.pvalue
        FROM profileinstancesettings s
        JOIN profiles p ON p.profileid = s.profileid AND p.movedtobin IS NULL
        WHERE lower(s.classname) LIKE lower(%(pat)s)
        ORDER BY s.classname, p.profileid
    """,
    "find_device_settings": """
        SELECT tc.tcname AS device_name, s.classname, s.instancenr, s.pvalue
        FROM thinclientsettings s
        JOIN thinclient tc ON tc.tcid = s.tcid AND tc.movedtobin IS NULL
        WHERE lower(s.classname) LIKE lower(%(pat)s)
        ORDER BY s.classname, tc.tcname
    """,
    "find_device_instance_settings": """
        SELECT tc.tcname AS device_name, s.classname, s.instanceid AS instancenr, s.pvalue
        FROM thinclientinstancesettings s
        JOIN thinclient tc ON tc.tcid = s.tcid AND tc.movedtobin IS NULL
        WHERE lower(s.classname) LIKE lower(%(pat)s)
        ORDER BY s.classname, tc.tcname
    """,
    # hygiene report (hygiene.py)
    "fleet_profiles": "SELECT profileid, name FROM profiles WHERE movedtobin IS NULL",
    "fleet_devices": "SELECT tcid, tcname AS name FROM thinclient WHERE movedtobin IS NULL",
    # version spread (fleet_overview.py)
    "fleet_device_os": """
        SELECT tc.tcid, tc.tcname AS name, f.version AS os_version
        FROM thinclient tc LEFT JOIN firmware f ON f.firmwareid = tc.firmwareid
        WHERE tc.movedtobin IS NULL
    """,
    "fleet_device_apps": """
        SELECT i.tcid, v.app_name, v.app_version
        FROM thinclient_app_installation i
        JOIN app_version v ON v.app_version_id = i.app_version_id
        JOIN thinclient tc ON tc.tcid = i.tcid AND tc.movedtobin IS NULL
    """,
    "fleet_profile_setting_counts": "SELECT profileid, count(*) AS n FROM profilesettings GROUP BY profileid",
    "fleet_profile_instance_counts": "SELECT profileid, count(*) AS n FROM profileinstances GROUP BY profileid",
    "fleet_app_errors": """
        SELECT tc.tcname AS device, v.app_name, v.app_version, i.state
        FROM thinclient_app_installation i
        JOIN thinclient tc ON tc.tcid = i.tcid AND tc.movedtobin IS NULL
        JOIN app_version v ON v.app_version_id = i.app_version_id
        WHERE i.is_error
    """,
}
