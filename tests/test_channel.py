"""Unit tests for devices with several channels — no hardware required."""
from struct import pack
from unittest.mock import MagicMock

import pytest

from gs_usb.constants import (
    GS_CAN_FEATURE_BT_CONST_EXT, GS_CAN_FEATURE_GET_STATE,
    GS_CAN_FEATURE_IDENTIFY, GS_CAN_FEATURE_TERMINATION,
)
from gs_usb.gs_usb import GsUsb
from gs_usb.gs_usb_frame import GsUsbFrame

FEATURES = (
    GS_CAN_FEATURE_BT_CONST_EXT | GS_CAN_FEATURE_GET_STATE
    | GS_CAN_FEATURE_IDENTIFY | GS_CAN_FEATURE_TERMINATION
)


def make_device():
    device = MagicMock()
    device.is_kernel_driver_active.return_value = False

    def ctrl_transfer(request_type, request, value, index, data_or_length):
        if request_type == 0xC1:
            return pack("<I", FEATURES).ljust(data_or_length, b"\x00")
        return len(data_or_length)

    device.ctrl_transfer.side_effect = ctrl_transfer
    return device


@pytest.mark.parametrize("kwargs,channel", [({}, 0), ({"channel": 2}, 2)])
def test_requests_go_to_channel(kwargs, channel):
    device = make_device()
    gs_usb = GsUsb(device, **kwargs)
    gs_usb.set_timing(1, 12, 2, 1, 6)
    gs_usb.set_data_timing(0, 15, 4, 4, 2)
    gs_usb.start()
    gs_usb.get_state()
    gs_usb.identify(True)
    gs_usb.get_termination()
    gs_usb.set_termination(True)
    gs_usb.stop()

    calls = [call.args for call in device.ctrl_transfer.call_args_list]
    assert {request for _, request, *_ in calls} == {1, 2, 4, 7, 10, 11, 12, 13, 14}
    assert {value for _, _, value, *_ in calls} == {channel}


@pytest.mark.parametrize("kwargs,channel", [({}, 0), ({"channel": 2}, 2)])
def test_send_uses_channel(kwargs, channel):
    device = make_device()
    assert GsUsb(device, **kwargs).send(GsUsbFrame(can_id=0x123, data=b"\x01"))

    _endpoint, data = device.write.call_args.args
    assert data[9] == channel
