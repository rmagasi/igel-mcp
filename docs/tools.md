# Tools and example questions

## Example questions

| Ask | Answered by |
|---|---|
| How many devices are online, and which IGEL OS versions run in the fleet? | `ums_summary`, `ums_os_versions` |
| Which keyboard layout applies on tc01, and where does it come from? | `ums_effective_settings` |
| Which devices carry settings made on the device itself instead of in a profile? | `ums_device_settings_report` |
| Which profile sets the wallpaper, where is the time zone configured? | `ums_find_setting` |
| What differs between these two profiles, why do these two devices behave differently? | `ums_compare_profiles`, `ums_compare_devices` |
| What is left lying around: unused profiles, empty directories, devices no profile reaches? | `ums_hygiene_report` |
| Which profiles reach the most devices, what would a change to this profile touch? | `ums_profile_usage` |
| Is the fleet on one version, which devices are behind? | `ums_version_spread` |
| Which licenses expire in the next 30 days? | `ums_license_overview` |
| Which apps failed to install, and on which devices? | `ums_app_overview`, `ums_get_device` |
| Is tc02 reachable right now? | `imi_device_online` |
| Who logged in on tc01 last week? | `ums_login_history` |
| How many devices are in Site-05, including all subdirectories? | `ums_directory_tree` |
| Document this UMS: directories, profiles, assignments, views | several tools, with the documentation template of the skill |

## Tools

Database tools:

| Tool | Answers |
|---|---|
| `ums_summary` | UMS version, device count, online devices, directories, profiles, views |
| `ums_list_devices` | Devices with IP, OS version, online state, directory, with filters |
| `ums_get_device` | Everything about one device: hardware, profiles, apps, licenses, adapters, attributes |
| `ums_directory_tree`, `ums_devices_in_directory` | Directory structure and the devices below a directory |
| `ums_list_profiles`, `ums_profile_settings` | Profiles, where they are assigned, their settings |
| `ums_effective_settings` | Which value actually applies on a device and where it comes from, following the UMS profile priority rules (verified against the Web App) |
| `ums_device_settings_report` | Fleet-wide: settings stored on devices themselves, per setting and per device, each marked active or overridden by a profile |
| `ums_find_setting` | Where a setting is set in the whole UMS: every profile with its value, and the devices that carry it themselves |
| `ums_compare_profiles` | Two profiles side by side: settings only one sets, settings with different values |
| `ums_compare_devices` | Two devices side by side: effective values and sources that differ, profiles only one of them gets |
| `ums_hygiene_report` | Profiles assigned nowhere or without settings, directories without devices, devices no profile reaches, app installations with errors |
| `ums_profile_usage` | Per profile: devices reached directly and through directories, and the directories it is assigned to |
| `ums_version_spread` | IGEL OS and app versions with device counts, the most common version and the devices on another one |
| `ums_list_views` | Saved views and their filters |
| `ums_os_versions`, `ums_app_overview`, `ums_license_overview` | Fleet overviews, licenses expiring soon |
| `ums_login_history` | User logins on devices. Personal data, off by default, see [What leaves your network](safety.md#what-leaves-your-network) |
| `db_list_tables`, `db_describe_table`, `db_find_columns`, `db_sample_rows` | Explore the UMS database |
| `db_query` | One read-only SELECT for anything else |
| `db_schema_map` | The map of the UMS tables ([docs](schema-map-ums-12.15.100.md)) |

IMI tools:

| Tool | Answers |
|---|---|
| `imi_list_devices`, `imi_get_device` | Devices, and one device with hardware, network adapters, custom attributes |
| `imi_device_online` | Live check: is the device reachable right now (the UMS contacts it) |
| `imi_device_profiles` | Profiles of a device in the priority order the UMS computes |
| `imi_directory_tree`, `imi_devices_in_directory` | Directory structure, devices below a directory |
| `imi_list_profiles`, `imi_profile_assignments` | Profiles and where they are assigned |
| `imi_list_firmwares` | Firmware versions with device counts |
| `imi_login_history` | User logins on devices. Personal data, off by default |
| `imi_assets` | Asset inventory (peripherals) and its history |

Configure the database, the IMI or both, igel-mcp only offers the tools of the configured sources. Online state comes from the UMS, only `imi_device_online` asks the UMS to contact a device. Long lists stop at 200 rows and say so, the overview tools give totals.

## Skill

[`skills/igel-ums`](../skills/igel-ums/SKILL.md) is an Agent Skill for Claude that goes with the server: which tool answers which question, how to read the data, the IGEL concepts and profile priority rules, troubleshooting playbooks and a template for documenting an environment. Add it to Claude as a skill (upload the folder, or copy it into your skills directory). The server also serves the skill itself over MCP (SEP-2640 Skills Extension): resources under `skill://igel-ums/...` plus `skills/list` and `skills/get`, so hosts that support the extension load the version that matches the installed tools. Few hosts read MCP-served skills yet, the copy in the repo stays for them.

---

Back to the [README](../README.md).
