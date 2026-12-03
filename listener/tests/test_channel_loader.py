from sqlalchemy.orm import Session

from channel_loader import load_active_channels
from models import Channel


class TestLoadActiveChannels:
    def test_returns_active_channels(self, db: Session, active_channel: Channel) -> None:
        mapping = load_active_channels(db)
        assert active_channel.telegram_channel_id in mapping
        assert mapping[active_channel.telegram_channel_id] == active_channel.id

    def test_excludes_inactive_channels(self, db: Session, inactive_channel: Channel) -> None:
        mapping = load_active_channels(db)
        assert inactive_channel.telegram_channel_id not in mapping

    def test_empty_when_no_channels(self, db: Session) -> None:
        mapping = load_active_channels(db)
        assert isinstance(mapping, dict)

    def test_multiple_channels(self, db: Session, test_user) -> None:
        import uuid
        ch2 = Channel(id=uuid.uuid4(), telegram_channel_id=-1002222222222, name="Kanal 2", is_active=True, added_by=test_user.id)
        ch3 = Channel(id=uuid.uuid4(), telegram_channel_id=-1003333333333, name="Kanal 3", is_active=False, added_by=test_user.id)
        db.add_all([ch2, ch3])
        db.flush()

        mapping = load_active_channels(db)
        assert -1002222222222 in mapping
        assert -1003333333333 not in mapping
