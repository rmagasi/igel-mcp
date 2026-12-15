# UMS database schema map - UMS 12.15.100

**Status:** Draft v0.2 - 2026-11-23 (v0.2: checked with two devices, directories, a profile with a Wi-Fi password and a view)
**Source:** `pg_dump --schema-only` of the lab UMS (PostgreSQL 16, schema `rmlogin`), row counts and sample queries in the lab. The dump itself stays out of git
**Other databases:** the embedded Derby database and SQL Server have the same tables and columns, plus the empty legacy table `rmsequences`. Types on SQL Server: boolean is bit, bytea is varbinary, bigint is decimal, timestamp is datetime
**Scope:** the tables igel-mcp's database module (phase 1b) needs. Not documented by IGEL, so everything here is observed, not guaranteed, and can change with every UMS release

## 1. Overview

| Item | Value |
|---|---|
| Schema version | `schemaversion`: major 12, minor 15 |
| Tables | 321, of which about 70 hold rows in the lab (2 devices, 3 directories, 1 profile, 1 view) |
| Views | 3: `v_evtmessages`, `v_logmsg`, `tpe_ios_devices` |
| Foreign keys | 350, so most joins are declared and safe to follow |
| Recycle bin | many tables have `movedtobin`. Deleted objects stay in the table until the bin is emptied, so every query filters `movedtobin IS NULL` |
| Timestamps | `timestamp without time zone`. The lab server runs on UTC, so the values are UTC |
| Device keys | `thinclient.tcid` (integer, internal) and `thinclient.unit_id` (the MAC in upper case without separators, `unit_id_type` = `macaddress`). Some tables join on `tcid`, others on `unit_id`, hardware on `macaddress` |

## 2. Core relations

```mermaid
erDiagram
  firmware ||--o{ thinclient : firmwareid
  thinclient ||--o| hardware_information : "macaddress = mac"
  thinclient ||--o| tc_connection_state : unit_id
  thinclient ||--o{ networkadapter_information : tcid
  thinclient ||--o{ tc_license_status_info : tcid
  thinclient ||--o{ tclogin : tcid
  thinclient ||--o{ thinclientsettings : tcid
  thinclient ||--o{ thinclient_app_installation : tcid
  thinclient ||--o{ thinclientattributevalues : tcid
  thinclient ||--o{ thinclientisindirectory : tcid
  directories ||--o{ thinclientisindirectory : dirid
  directories ||--o{ directories : memberof
  directories ||--o{ directoryhasprofile : dirid
  profiles ||--o{ directoryhasprofile : profileid
  profiles ||--o{ thinclienthasprofile : profileid
  thinclient ||--o{ thinclienthasprofile : tcid
  app_version ||--o{ thinclient_app_installation : app_version_id
  app_line ||--o{ app_version : app_line_id
  thinclientattributes ||--o{ thinclientattributevalues : attrid
```

## 3. Domains

### 3.1 Devices

| Table | Key | Holds | Lab |
|---|---|---|---|
| `thinclient` | `tcid` | Name, unit ID, MAC, last IP, network name, site, department, cost center, comment, asset ID, serial, product ID, OS type, protocol (`UNIFIED` for OS 12), license model, last boot, uptime and usage time, BCDR and emergency mode fields | 1 |
| `firmware` | `firmwareid` | Model name, version, type, magic number. One row per firmware a device or profile uses | 1 (`12.10.1+2`) |
| `hardware_information` | `mac` | CPU, memory, flash, network speed, graphics, monitors 1 and 2, BIOS, device type, battery, boot mode | 1 |
| `monitor_information` | `mac`, key | Further monitor details as key and value | 3 |
| `networkadapter_information` | `tcid`, `mac` | Adapters with type, name and state | 1 |
| `tc_connection_state` | `unit_id`, `type` | `current_state` (`CONNECTED` or `DISCONNECTED`), `state_update_time` (last confirmation of the state, see below), connector process, reverse proxy flag | 2 |
| `tc_supported_features` | `unit_id`, `type`, feature | Features the device reports, for example `assetinfo`, `caproxy`, `identitybroker` | 8 |
| `tc_license_status_info` | `tcid`, `service_id` | License state and expiry per service set | 3 |
| `tc_client_certificate` | `unit_id`, `type` | Device certificate, SHA-1, revoked flag, registration date | 1 |
| `windows_info` | `tcid` | Windows endpoint data (BCDR, BitLocker, TPM, rmagent) | 0 |
| `usg_connected_thinclient` | `unit_id` | Devices connected through the IGEL Cloud Gateway | 0 |

`tc_connection_state` is the interesting one: it answers "is this device online" from the database, without the IMI `online` facet, which opens a live connection to every device. Verified: `tc02` shut down shows `DISCONNECTED` with the time it went offline, `tc01` running shows `CONNECTED`.

`state_update_time` is not the time the state began. The UMS writes it on every state change and refreshes it regularly in between: in the lab both devices carried the same value, read as 12:43:00, 12:48:00 and 12:53:00 on 2026-11-24, so the UMS refreshes it about every 5 minutes for all devices at once. A clean shutdown showed up right away (`tc02`, DISCONNECTED at 21:04:41). Not tested yet: how long a device that loses power or network keeps showing `CONNECTED`. igel-mcp returns the field as `state_checked_utc`.

`thinclient.last_contact` is empty for the OS 12 device in the lab, so it is not a reliable "last seen" for OS 12. `tc_connection_state.state_update_time` only says when the current state was last confirmed, so there is no reliable "last seen" for an offline OS 12 device yet.

### 3.2 Structure: directories and profiles

| Table | Holds |
|---|---|
| `directories` | Device directories as a tree (`memberof` points to the parent, empty for a top-level directory), `type` = `tc` for device directories |
| `thinclientisindirectory` | Device to directory |
| `profiles` | Name, description, firmware, type, master profile flag, architecture |
| `profiledirectories`, `profilestoredin` | Profile folder tree and which profile sits where |
| `thinclienthasprofile` | Profile assigned directly to a device |
| `directoryhasprofile` | Profile assigned to a directory, inherited by the devices below it |
| `masterprofiledirectories`, `masterprofilestoredin` | Master profiles |

The effective profiles of a device are its direct assignments plus those of every directory above it. That needs a recursive query (section 5). OS 12 profiles are based on an app: `profile_based_on_app` links the lab profile to the `base_system` app line.

### 3.3 Views

Views created in the Web App are stored in `advanced_search` (name, type `view`, scope `tc`, owner, shared flag, `movedtobin`) and `advanced_search_query`. The query is kept twice:

- `query_string`: the UMS internal HQL, against Java entities, with a permission join
- `wql_string`: a short readable filter, lab sample `firmware.version = '12.10.1+2'`

The older tables `tcviews`, `tcviewcriterions`, `tcviewconstraints`, `tcviewdirectories` and `tcviewstoredin` stay empty for a Web App view, they probably belong to Console views. The database module lists views with their `wql_string`. For simple filters it can translate the WQL to SQL and list the devices itself, everything else waits for IMI (`thinclientview`) once licensed.

### 3.4 Custom device attributes

| Table | Holds |
|---|---|
| `thinclientattributes` | Definition: name, internal name, type, overwrite rule, UUID |
| `thinclientattributevalues` | Value per device and attribute (`varchar(100)`, matching the documented 100 character limit) |
| `thinclientattributelistitem` | Allowed values for list attributes |

Values set by admins or by scripts land here. The feature needs the Standard license.

### 3.5 Settings

| Table | Holds | Lab |
|---|---|---|
| `pclass` | Every setting by class name and data type | 6,028 |
| `defaultvalues` | Default per setting and firmware | 10,244 |
| `thinclientsettings` | Settings changed directly on a device. Values are stored in angle brackets, for example `<de_CH>` | 5 |
| `profilesettings` | Settings of a profile | 0 |
| `profileinstances` | Instances in a profile (sessions, Wi-Fi networks and other repeatable items, `%` in the class name), with `instanceid` | 2 |
| `profileinstancesettings` | Settings per profile instance, keyed by `instanceid` (not `instancenr`) | 77 |
| `thinclientinstancesettings`, `tcsettingsforprofileinstances` | The same for instances on devices | 0 |
| `usersettings`, `userinstancesettings` | User-based settings | 0 |

The effective configuration of a device follows the UMS profile priority rules (kb.igel.com, "Summary - Prioritization of IGEL UMS Profiles"): a profile beats a setting made on the device, the closer standard profile beats the one further away (direct, then the device's directory, then each directory above), on an equal footing the higher profile ID wins, priority profiles beat all standard profiles in reverse order. General settings and fixed instances (`profilesettings`, `instancenr`) are overridden, free instances (`profileinstances`, `profileinstancesettings`) add up. Defaults come from `app_defaultvalues` of the device's installed app versions, with `defaultvalues` per firmware as fallback.

igel-mcp computes this in Python (`ums_effective_settings`), not in SQL. Verified on 2026-11-24 with four test profiles against the Web App Device Configurator: direct beats directory beats parent, newer profile wins on the same level, profile beats device setting, device setting stays without a profile. Keyboard layout German is stored as `de_DE`. Not tested: priority profiles (need a UMS license), Shared Workplace, profile variables, `overridesessions`.

### 3.6 Apps

| Table | Holds |
|---|---|
| `app_line` | An app (for example `base_system`), newest known version, default version, auto update flags |
| `app_version` | A version of an app line, with release date, size, import info |
| `thinclient_app_assignment` | App line and version assigned to a device |
| `thinclient_dir_app_assignment` | App line and version assigned to a directory |
| `thinclient_app_installation` | Install state per device and app version, error flag, state date |

This answers open question 7 of the plan: installed app versions per device are in the database, even though no IMI resource was found for them. Lab sample: `base_system 12.10.1+2`, state `LimitedFunctionality`, error flag true (starter license).

### 3.7 Logins, assets, jobs, logs

| Table | Holds |
|---|---|
| `tclogin` | User logins on devices: user name, result, login and logoff time, logon type |
| `asset_info`, `asset_to_tc`, `asset_detail`, `asset_history` | Peripherals (USB, Bluetooth) and their history |
| `job`, `job_tc`, `job_exec`, `command_exec` | Scheduled jobs and the result per device |
| `admintask`, `admintask_exec` | Administrative tasks (34 internal ones in the lab) and their runs |
| `evtmessages`, `evtmsgvalues`, view `v_evtmessages` | Device events |
| `logmsg` and detail tables, view `v_logmsg` | UMS audit log |
| `secureaccesslog` | Remote sessions to devices (VNC, secure terminal): who, when, from where |

### 3.8 UMS administration

| Table | Holds |
|---|---|
| `trustees` | Admin users and groups (lab: `DBUSER`, `rmlogin`, `mcp-readonly`) |
| `trusteeuser`, `trusteegroup`, `groupmember` | Users, groups and membership. `trusteeuser.pw` is locked |
| `ace` | Permissions per object and trustee |
| `schemaversion`, `rmhost`, `epr_processes`, `epr_cluster` | UMS version, servers and processes |
| `certificate`, `keystore_entries` | UMS certificates. Private keys are locked |
| `config_settings` | UMS server settings as key and value (224 rows) |

## 4. Secrets

Two layers:

1. **Column lock in the database:** `mcp_reader` cannot read 59 columns in 34 tables and views (keys, passwords, tokens, license keys). Script `sql/mcp_reader_column_lock.sql`. `SELECT *` fails on those tables, so the module always lists columns
2. **Settings rows:** passwords in settings are ordinary rows in the settings tables, a column lock cannot catch them. There is no separate data type for them in `pclass` (they are `string`, `bool` and others). They are recognisable by the class name: 326 classes match `passw|crypt|secret|passphrase|keytab`, for example `auth.login.autologin.password`, `network.interfaces.wirelesslan.device0.alt_ssid%.wpa.crypt_password`, `auth.cloudidp.client_secret`. The module masks the value of every matching class in all settings tables. The pattern also catches harmless flags (`kernel.install_all_crypto_modules`), which is the safe side

How the UMS stores such a password, seen with a fake WPA key in the lab profile: `wpa.passphrase_crypt_password` holds `<001...>`, 50 hex characters after a `001` prefix, so not plain text. Unset password fields hold `<>`. The device needs the real key to join the network, so the value can most likely be turned back into the password with a key the UMS or the device holds (an inference, not verified). Masking is therefore a must, not just extra safety. A password set in the Web App needs its own "Set password" step, otherwise the field stays empty

`config_settings` and `machinespecific` still need a look for secrets in values.

## 5. Tested queries

All run as `mcp_reader` on 2026-11-23.

Device inventory with OS version, hardware and online state:

```sql
SELECT tc.tcid, tc.tcname, tc.unit_id, tc.lastknownip, f.version AS os_version,
       hw.devicetype, hw.cpu_type, hw.memorysize, cs.current_state, cs.state_update_time
FROM rmlogin.thinclient tc
JOIN rmlogin.firmware f ON f.firmwareid = tc.firmwareid
LEFT JOIN rmlogin.hardware_information hw ON hw.mac = tc.macaddress
LEFT JOIN rmlogin.tc_connection_state cs ON cs.unit_id = tc.unit_id AND cs.type = 'IGEL'
WHERE tc.movedtobin IS NULL
```

Device licenses by expiry:

```sql
SELECT tc.tcname, l.service_id, l.license_state, l.expiration_date
FROM rmlogin.tc_license_status_info l
JOIN rmlogin.thinclient tc ON tc.tcid = l.tcid
WHERE l.license_state = 'LICENSED'
ORDER BY l.expiration_date
```

App install state per device:

```sql
SELECT tc.tcname, v.app_name, v.app_version, i.state, i.is_error, i.state_date
FROM rmlogin.thinclient_app_installation i
JOIN rmlogin.thinclient tc ON tc.tcid = i.tcid
JOIN rmlogin.app_version v ON v.app_version_id = i.app_version_id
```

Device settings with secrets masked:

```sql
SELECT tc.tcname, s.classname, s.instancenr,
       CASE WHEN s.classname ~* '(passw|crypt|secret|passphrase|keytab)'
            THEN '***hidden***' ELSE s.pvalue END AS value
FROM rmlogin.thinclientsettings s
JOIN rmlogin.thinclient tc ON tc.tcid = s.tcid
```

Effective profiles per device, direct and inherited from every directory above:

```sql
WITH RECURSIVE up AS (
  SELECT td.tcid, d.dirid, d.memberof
  FROM rmlogin.thinclientisindirectory td
  JOIN rmlogin.directories d ON d.dirid = td.dirid
  UNION ALL
  SELECT up.tcid, d.dirid, d.memberof
  FROM up JOIN rmlogin.directories d ON d.dirid = up.memberof
)
SELECT tc.tcname, p.name AS profile, 'directory ' || d.name AS via
FROM up
JOIN rmlogin.directoryhasprofile dp ON dp.dirid = up.dirid
JOIN rmlogin.profiles p ON p.profileid = dp.profileid AND p.movedtobin IS NULL
JOIN rmlogin.directories d ON d.dirid = up.dirid
JOIN rmlogin.thinclient tc ON tc.tcid = up.tcid
UNION ALL
SELECT tc.tcname, p.name, 'direct'
FROM rmlogin.thinclienthasprofile tp
JOIN rmlogin.profiles p USING (profileid)
JOIN rmlogin.thinclient tc USING (tcid)
ORDER BY 1
```

Lab result: `tc01` and `tc02` both get `Base` through the directory `Lab`.

Devices in a directory and all directories below it:

```sql
WITH RECURSIVE tree AS (
  SELECT dirid FROM rmlogin.directories WHERE dirid = :dirid AND movedtobin IS NULL
  UNION ALL
  SELECT d.dirid FROM rmlogin.directories d
  JOIN tree t ON d.memberof = t.dirid
  WHERE d.movedtobin IS NULL
)
SELECT tc.tcid, tc.tcname, tc.unit_id
FROM rmlogin.thinclient tc
JOIN rmlogin.thinclientisindirectory td ON td.tcid = tc.tcid
JOIN tree ON tree.dirid = td.dirid
WHERE tc.movedtobin IS NULL
```

Lab result for `Lab` (dirid 92): `tc01` and `tc02`, found through `Office` and `Test`.

## 6. Open points

- How long a device that loses power or network keeps showing `CONNECTED` (hard power-off of a lab VM)
- Whether a device can sit in more than one directory (`thinclientisindirectory` allows it by key)
- Profile priority order: which column or table decides it
- WQL syntax beyond a single comparison (AND, OR, other fields), to decide what the module can translate
- The UMS audit log: `v_logmsg` stays empty although directories, a profile and a view were created. Web App changes are logged elsewhere, or not at all by default
- `tclogin` content once a user logs in on a device
- Secrets in `config_settings` and `machinespecific` values
- Whether the UMS keeps relevant state outside the database (plan, open question 11)
- Diff this map against the next UMS release

Still needed in the lab: one user login on a device (for `tclogin`), a view with more than one condition.
