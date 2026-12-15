-- igel-mcp: column lock for the read-only database role mcp_reader
--
-- mcp_reader gets SELECT on all tables of the UMS schema. This script takes
-- table-wide SELECT away from every table that holds a secret column, and
-- grants SELECT on the remaining columns only. A bug in igel-mcp or a direct
-- psql login as mcp_reader then cannot read keys, passwords or tokens.
--
-- Built from the UMS 12.15.100 schema (2026-11-23, extended 2026-11-27). Run as a superuser or
-- the schema owner, safe to run again. Re-run after every UMS update and
-- check the schema diff for new secret columns, because the default
-- privileges grant SELECT on new tables to mcp_reader.
--
-- Not covered: secrets stored as values in ordinary rows (profile and device
-- settings). igel-mcp filters those itself.
--
-- Usage: psql -d umsdb -v ON_ERROR_STOP=1 -f mcp_reader_column_lock.sql

DO $$
DECLARE
  secret text[] := ARRAY[
    'ad_ldap_config.user_pw',
    'ad_realm.browse_user_pw',
    'ald_token.token',
    'ald_token.activation_key',
    'ald_token.product_key',
    'apo_brepository.userpassword',
    'apo_brepository.adminpassword',
    'auth_remember_me_token.token',
    'certificate.private_key',
    'dsa_license.activationkey',
    'dsa_license.license_key',
    'external_storage.secret_ref',
    'fw_customization.pw',
    'idp_client_registration.client_secret',
    'keystore_entries.private_key',
    'license_deployment_exec.ald_token',
    'oauth2_authorization.access_token_value',
    'oauth2_authorization.oidc_id_token_value',
    'oauth2_authorization.refresh_token_value',
    'oauth2_authorized_client.access_token_value',
    'oauth2_authorized_client.refresh_token_value',
    'oauth2_registered_client.client_secret',
    'onboarding_token.token',
    'push_certificate_renewal.renew_private_key',
    'remoteaccesspassword.password',
    'service_auth.private_key',
    'service_auth.key_certificate',
    'tcuser.password',
    'thinclienthassecret.certificate',
    'tpe_ios.push_token',
    'tpe_ios.unlock_token',
    'trusteeuser.pw',
    'ums_proxys.proxy_password',
    'urlfile.password',
    'user_registration_mdm.identity_certificate',
    'user_registration_otm.password',
    'user_registration_otm.password_hashed',
    'user_registration_tc.password',
    'user_registration_tc.password_hashed',
    'user_registration_ums.password',
    'usg_user_registration.password',
    'usg_user_registration.onetimepassword',
    'usg_user_registration.identity_certificate',
    -- added 2026-11-27: license keys and files, OAuth codes, session data,
    -- device terminal keys, the iOS device view
    'auth_login_session_attributes.attribute_bytes',
    'auth_remember_me_token.series',
    'dsa_license.license_file',
    'epr_ums_license_files.epr_license_actkey',
    'epr_ums_license_files.epr_license_content',
    'oauth2_authorization.attributes',
    'oauth2_authorization.authorization_code_value',
    'oauth2_authorization.device_code_value',
    'oauth2_authorization.state',
    'oauth2_authorization.user_code_value',
    'thinclient.activationkey',
    'thinclient.terminalkey',
    'tpe_ios.push_magic',
    'tpe_ios_devices.push_magic',
    'tpe_ios_devices.push_token',
    'tpe_ios_devices.unlock_token'
  ];
  s text;
  t text;
  c text;
  cols text;
BEGIN
  FOR t IN SELECT DISTINCT split_part(x, '.', 1) FROM unnest(secret) AS x ORDER BY 1 LOOP
    IF to_regclass(format('rmlogin.%I', t)) IS NULL THEN
      RAISE NOTICE 'skipped, table not found: %', t;
      CONTINUE;
    END IF;
    EXECUTE format('REVOKE SELECT ON rmlogin.%I FROM mcp_reader', t);
    SELECT string_agg(quote_ident(column_name), ', ' ORDER BY ordinal_position) INTO cols
      FROM information_schema.columns
     WHERE table_schema = 'rmlogin' AND table_name = t
       AND (t || '.' || column_name) <> ALL (secret);
    IF cols IS NOT NULL THEN
      EXECUTE format('GRANT SELECT (%s) ON rmlogin.%I TO mcp_reader', cols, t);
    END IF;
  END LOOP;
  FOREACH s IN ARRAY secret LOOP
    t := split_part(s, '.', 1);
    c := split_part(s, '.', 2);
    IF EXISTS (SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'rmlogin' AND table_name = t AND column_name = c) THEN
      EXECUTE format('REVOKE SELECT (%I) ON rmlogin.%I FROM mcp_reader', c, t);
    ELSE
      RAISE NOTICE 'skipped, column not found: %', s;
    END IF;
  END LOOP;
END $$;
