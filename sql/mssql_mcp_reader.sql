-- Read-only login for igel-mcp on a UMS database in Microsoft SQL Server.
-- Run as sysadmin, or as a login with ALTER ANY LOGIN that is db_owner in the UMS database.
-- Replace <database>, <schema> and the password first (Windows password policy applies,
-- avoid ; ' " { } = in the password, they break connection strings).
-- Re-run the DENY part after every UMS update: new secret columns are not covered automatically.
-- Secret columns: same list as sql/mcp_reader_column_lock.sql and SECRET_COLUMNS in masking.py
-- (59 columns in 34 tables and views on UMS 12.15.100, extended 2026-11-27).

USE [master]
GO
CREATE LOGIN [mcp_reader] WITH PASSWORD = N'<choose a password>', DEFAULT_DATABASE = [<database>], CHECK_POLICY = ON
GO
USE [<database>]
GO
CREATE USER [mcp_reader] FOR LOGIN [mcp_reader] WITH DEFAULT_SCHEMA = [<schema>]
GO
ALTER ROLE [db_datareader] ADD MEMBER [mcp_reader]
GO
-- No SELECT on secret columns. A query that touches one fails, SELECT * on these tables fails too.
DENY SELECT ON [<schema>].[ad_ldap_config] ([user_pw]) TO [mcp_reader]
DENY SELECT ON [<schema>].[ad_realm] ([browse_user_pw]) TO [mcp_reader]
DENY SELECT ON [<schema>].[ald_token] ([activation_key], [product_key], [token]) TO [mcp_reader]
DENY SELECT ON [<schema>].[apo_brepository] ([adminpassword], [userpassword]) TO [mcp_reader]
DENY SELECT ON [<schema>].[auth_login_session_attributes] ([attribute_bytes]) TO [mcp_reader]
DENY SELECT ON [<schema>].[auth_remember_me_token] ([series], [token]) TO [mcp_reader]
DENY SELECT ON [<schema>].[certificate] ([private_key]) TO [mcp_reader]
DENY SELECT ON [<schema>].[dsa_license] ([activationkey], [license_file], [license_key]) TO [mcp_reader]
DENY SELECT ON [<schema>].[epr_ums_license_files] ([epr_license_actkey], [epr_license_content]) TO [mcp_reader]
DENY SELECT ON [<schema>].[external_storage] ([secret_ref]) TO [mcp_reader]
DENY SELECT ON [<schema>].[fw_customization] ([pw]) TO [mcp_reader]
DENY SELECT ON [<schema>].[idp_client_registration] ([client_secret]) TO [mcp_reader]
DENY SELECT ON [<schema>].[keystore_entries] ([private_key]) TO [mcp_reader]
DENY SELECT ON [<schema>].[license_deployment_exec] ([ald_token]) TO [mcp_reader]
DENY SELECT ON [<schema>].[oauth2_authorization] ([access_token_value], [attributes], [authorization_code_value], [device_code_value], [oidc_id_token_value], [refresh_token_value], [state], [user_code_value]) TO [mcp_reader]
DENY SELECT ON [<schema>].[oauth2_authorized_client] ([access_token_value], [refresh_token_value]) TO [mcp_reader]
DENY SELECT ON [<schema>].[oauth2_registered_client] ([client_secret]) TO [mcp_reader]
DENY SELECT ON [<schema>].[onboarding_token] ([token]) TO [mcp_reader]
DENY SELECT ON [<schema>].[push_certificate_renewal] ([renew_private_key]) TO [mcp_reader]
DENY SELECT ON [<schema>].[remoteaccesspassword] ([password]) TO [mcp_reader]
DENY SELECT ON [<schema>].[service_auth] ([key_certificate], [private_key]) TO [mcp_reader]
DENY SELECT ON [<schema>].[tcuser] ([password]) TO [mcp_reader]
DENY SELECT ON [<schema>].[thinclient] ([activationkey], [terminalkey]) TO [mcp_reader]
DENY SELECT ON [<schema>].[thinclienthassecret] ([certificate]) TO [mcp_reader]
DENY SELECT ON [<schema>].[tpe_ios] ([push_magic], [push_token], [unlock_token]) TO [mcp_reader]
DENY SELECT ON [<schema>].[tpe_ios_devices] ([push_magic], [push_token], [unlock_token]) TO [mcp_reader]
DENY SELECT ON [<schema>].[trusteeuser] ([pw]) TO [mcp_reader]
DENY SELECT ON [<schema>].[ums_proxys] ([proxy_password]) TO [mcp_reader]
DENY SELECT ON [<schema>].[urlfile] ([password]) TO [mcp_reader]
DENY SELECT ON [<schema>].[user_registration_mdm] ([identity_certificate]) TO [mcp_reader]
DENY SELECT ON [<schema>].[user_registration_otm] ([password], [password_hashed]) TO [mcp_reader]
DENY SELECT ON [<schema>].[user_registration_tc] ([password], [password_hashed]) TO [mcp_reader]
DENY SELECT ON [<schema>].[user_registration_ums] ([password]) TO [mcp_reader]
DENY SELECT ON [<schema>].[usg_user_registration] ([identity_certificate], [onetimepassword], [password]) TO [mcp_reader]
GO

-- Check: every row must show a DENY
SELECT OBJECT_NAME(major_id) AS table_name, COL_NAME(major_id, minor_id) AS column_name, state_desc
FROM sys.database_permissions
WHERE grantee_principal_id = USER_ID('mcp_reader') AND minor_id > 0
ORDER BY 1, 2
GO
