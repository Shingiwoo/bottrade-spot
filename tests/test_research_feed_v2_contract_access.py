from pathlib import Path


def test_research_feed_v2_deploy_preserves_private_spot_root_and_grants_consumer_traverse_only():
    text = Path("scripts/deploy_spot_v4_research_feed_v2_publisher.sh").read_text(encoding="utf-8")
    assert "setfacl -m u:bottrade-execute:--x /mnt/spot" in text
    assert "chmod 0755 \"$BASE\" \"$CONTRACTS\"" in text
    assert "chmod 0755 /mnt/spot" not in text
    assert "u:bottrade-execute:rwx" not in text
    assert "u:bottrade-execute:rw" not in text
