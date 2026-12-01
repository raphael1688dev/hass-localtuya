"""Test for localtuya."""

from . import *
from custom_components.localtuya.core.pytuya import (
    MessageDispatcher,
    TuyaListener,
    TuyaProtocol,
)
from custom_components.localtuya.core.pytuya.const import CMDType, TuyaMessage


def create_protocol(version: float = 3.5) -> tuple[TuyaProtocol, Mock]:
    listener = Mock(spec=TuyaListener)
    protocol = TuyaProtocol(
        DEVICE_CONFIG["device_id"], DEVICE_CONFIG["local_key"], version, False, listener
    )
    return protocol, listener


def heartbeat_reply(seqno: int) -> TuyaMessage:
    return TuyaMessage(seqno, CMDType.HEART_BEAT, 0, b"", 0)


@pytest.mark.parametrize("version", [3.3, 3.5])
async def test_heartbeat_reply_advances_seqno(version):
    """A heartbeat reply ahead of the counter moves the next command's seqno past it."""
    protocol, _ = create_protocol(version)
    protocol.seqno = 5
    reply = heartbeat_reply(7)

    async def dispatch_reply():
        await asyncio.sleep(0)
        protocol.dispatcher._dispatch(reply)

    # gather, not create_task: tests.init() replaces asyncio.create_task.
    received, _ = await asyncio.gather(
        protocol.dispatcher.wait_for(
            MessageDispatcher.HEARTBEAT_SEQNO, CMDType.HEART_BEAT
        ),
        dispatch_reply(),
    )

    assert received is reply
    assert protocol.seqno == 8


@pytest.mark.parametrize("seqno", [0, 3, 5])
async def test_heartbeat_reply_never_moves_seqno_back(seqno):
    """Heartbeat replies at or behind the counter leave it and the listener alone."""
    protocol, listener = create_protocol()
    protocol.seqno = 6

    protocol.dispatcher._dispatch(heartbeat_reply(seqno))

    assert protocol.seqno == 6
    listener.status_updated.assert_not_called()
