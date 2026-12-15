-- Read-only Derby user for igel-mcp on the embedded UMS database.
-- Run once in ij, connected as rmlogin. Replace the password first.
-- Derby references:
--   https://db.apache.org/derby/docs/10.17/security/csecauthorcoarse.html

-- 1. Check the current lists. If readOnlyAccessUsers already holds users,
--    keep them in step 3 ('existing,mcp_reader', no spaces).
--    mcp_reader must not appear in fullAccessUsers.
VALUES SYSCS_UTIL.SYSCS_GET_DATABASE_PROPERTY('derby.database.readOnlyAccessUsers');
VALUES SYSCS_UTIL.SYSCS_GET_DATABASE_PROPERTY('derby.database.fullAccessUsers');

-- 2. The user
CALL SYSCS_UTIL.SYSCS_SET_DATABASE_PROPERTY('derby.user.mcp_reader', '<choose a password>');

-- 3. Read-only access
CALL SYSCS_UTIL.SYSCS_SET_DATABASE_PROPERTY('derby.database.readOnlyAccessUsers', 'mcp_reader');

-- 4. Check: shows mcp_reader
VALUES SYSCS_UTIL.SYSCS_GET_DATABASE_PROPERTY('derby.database.readOnlyAccessUsers');
