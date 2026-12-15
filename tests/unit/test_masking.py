from igel_mcp.masking import MASK, mask_rows


def test_secret_column_by_table():
    rows, n = mask_rows(["id", "pw", "permissions"], [[1, "hash", "x"]], table="trusteeuser")
    assert rows == [[1, MASK, "x"]] and n == 1


def test_secret_column_by_name_without_table():
    rows, n = mask_rows(["client_secret", "proxy_password", "name"], [["a", "b", "c"]])
    assert rows == [[MASK, MASK, "c"]] and n == 2


def test_harmless_columns_stay():
    cols = ["tcname", "pwprotected", "keystore_alias", "token_id", "unit_id"]
    rows, n = mask_rows(cols, [["tc01", "<none>", "alias", 5, "0A1B2C"]])
    assert rows == [["tc01", "<none>", "alias", 5, "0A1B2C"]] and n == 0


def test_setting_row_by_class_name():
    cols = ["classname", "instanceid", "pvalue"]
    data = [
        ["network.interfaces.wirelesslan.device0.alt_ssid%.wpa.passphrase_crypt_password", 2, "<abc>"],
        ["network.interfaces.wirelesslan.device0.alt_ssid%.network_name", 2, "<Office-WiFi>"],
    ]
    rows, n = mask_rows(cols, data)
    assert rows[0][2] == MASK and rows[1][2] == "<Office-WiFi>" and n == 1


def test_crypt_value_even_when_aliased():
    rows, n = mask_rows(["x"], [["<001" + "a1" * 25 + ">"]])
    assert rows == [[MASK]] and n == 1


def test_binary_becomes_size():
    rows, n = mask_rows(["icon"], [[b"\x00\x01\x02"]])
    assert rows == [["<binary, 3 bytes>"]] and n == 0


def test_none_stays_none():
    rows, n = mask_rows(["password"], [[None]])
    assert rows == [[None]] and n == 0


def test_password_hash_masked_by_content():
    for v in ["{ARGON2IDSHA512}$6$5bdd3aab8808d6fd391f6c38f3d5e929$2895c9f297b8",
              "$2a$10$abcdefghijklmnopqrstuv", "$argon2id$v=19$m=65536,t=3$abcdefgh"]:
        rows, n = mask_rows(["x"], [[v]])
        assert rows == [[MASK]] and n == 1


def test_ordinary_braces_not_masked():
    rows, n = mask_rows(["x"], [["{}"], ["$5 voucher"]])
    assert n == 0


def test_license_and_session_secrets_masked_by_name():
    from igel_mcp.masking import is_secret_column
    for col in ["epr_license_actkey", "terminalkey", "activationkey", "authorization_code_value",
                "device_code_value", "user_code_value", "push_magic", "license_file", "epr_license_content"]:
        assert is_secret_column(col), col


def test_generic_names_only_secret_in_their_table():
    from igel_mcp.masking import is_secret_column
    assert not is_secret_column("state")
    assert not is_secret_column("state", ["thinclient_app_installation"])
    assert is_secret_column("state", ["oauth2_authorization"])
    assert not is_secret_column("series", ["somewhere_else"])
    assert is_secret_column("series", ["auth_remember_me_token"])


def test_masking_by_table_for_generic_name():
    rows, n = mask_rows(["state"], [["x"]], table="oauth2_authorization")
    assert rows == [[MASK]] and n == 1
    rows, n = mask_rows(["state"], [["Installed"]], table="thinclient_app_installation")
    assert n == 0


def test_free_query_masks_by_the_tables_it_reads():
    from igel_mcp.masking import MASK, mask_rows, tables_with_secrets

    cols = ["id", "state", "series", "certificate"]
    row = [[1, "abc", "s-1", "MIIB"]]
    plain, n = mask_rows(cols, row)
    assert plain == row and n == 0      # by name alone these three look harmless
    masked, n = mask_rows(cols, row, tables=["oauth2_authorization", "auth_remember_me_token",
                                             "thinclienthassecret"])
    assert masked == [[1, MASK, MASK, MASK]] and n == 3
    other, _ = mask_rows(["state"], [["Installed"]], tables=["thinclient_app_installation"])
    assert other == [["Installed"]]
    assert tables_with_secrets(["Firmware", "CERTIFICATE", "thinclient"]) == ["certificate", "thinclient"]
