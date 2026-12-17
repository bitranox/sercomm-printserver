"""LpdClient against a loopback LPD server: the exact bytes on the wire and every error branch."""

from __future__ import annotations

import contextlib
import errno
import tempfile
from typing import IO, TYPE_CHECKING, NamedTuple

import pytest
from fake_lpd_server import FakeLpdServer
from print_sources import pipe_with

from sercomm_printserver.adapters.lpd import LpdClient
from sercomm_printserver.domain.endpoint import DeviceEndpoint, PrintJob
from sercomm_printserver.domain.errors import (
    DeviceResponseError,
    DeviceUnavailableError,
    PrintSourceChangedError,
    QueueRefusedError,
    SpoolError,
)
from sercomm_printserver.domain.print_data import PrintData

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from sercomm_printserver.application.ports import LpdPort

#: Protocol timing for the silent-server cases, not a test sleep.
_SHORT_TIMEOUT = 0.2
_WAIT = 10.0

_JOB = PrintJob(data=b"%!PS\nshowpage\n", name="report", user="alice", client_host="ws1")

#: The control file this client sends for ``_JOB`` with job number 42.
_CONTROL = b"Hws1\nPalice\nJreport\nldfA042ws1\nUdfA042ws1\nNreport\n"


def _endpoint(port: int, *, timeout: float = 5.0) -> DeviceEndpoint:
    return DeviceEndpoint(host="127.0.0.1", lpd_port=port, timeout=timeout)


def _client() -> LpdClient:
    return LpdClient(job_number=lambda: 42)


def _submit_bytes(queue: bytes, job: PrintJob | bytes, control: bytes) -> bytes:
    """Every byte a data-first submission of ``job`` (or of a job carrying these bytes) puts on the wire."""
    data = job if isinstance(job, bytes) else b"".join(job.data.pieces())
    return (
        b"\x02" + queue + b"\n"
        + b"\x03" + str(len(data)).encode() + b" dfA042ws1\n" + data + b"\x00"
        + b"\x02" + str(len(control)).encode() + b" cfA042ws1\n" + control + b"\x00"
    )  # fmt: skip


def test_the_client_satisfies_the_port() -> None:
    port: LpdPort = LpdClient()

    assert isinstance(port, LpdClient)


@pytest.mark.parametrize(("long_format", "command"), [(False, b"\x03L1\n"), (True, b"\x04L1\n")])
def test_queue_state_sends_the_command_and_returns_the_reply(long_format: bool, command: bytes) -> None:
    with FakeLpdServer(queue_reply=b"L1: no entries\n\xff") as server:
        text = _client().queue_state(_endpoint(server.port), "L1", long_format=long_format)
        assert server.finished.wait(_WAIT)

    assert bytes(server.received) == command
    assert text == "L1: no entries\n" + chr(0xFFFD)


def test_queue_state_returns_empty_text_when_the_device_closes_without_a_word() -> None:
    with FakeLpdServer() as server:
        text = _client().queue_state(_endpoint(server.port), "lp", long_format=False)
        assert server.finished.wait(_WAIT)

    assert text == ""
    assert bytes(server.received) == b"\x03lp\n"


def test_queue_state_refuses_a_reply_over_64_kib() -> None:
    with (
        FakeLpdServer(queue_reply=b"x" * (64 * 1024 + 1)) as server,
        pytest.raises(DeviceResponseError, match="more than 65536"),
    ):
        _client().queue_state(_endpoint(server.port), "L1", long_format=True)


def test_queue_state_on_a_silent_device_is_unavailable() -> None:
    with FakeLpdServer(silent=True) as server:
        with pytest.raises(DeviceUnavailableError, match=f"127.0.0.1:{server.port}"):
            _client().queue_state(_endpoint(server.port, timeout=_SHORT_TIMEOUT), "L1", long_format=False)
        assert server.finished.wait(_WAIT)

    assert bytes(server.received) == b"\x03L1\n"


def test_a_refused_connection_is_unavailable_and_names_the_address(closed_port: int) -> None:
    with pytest.raises(DeviceUnavailableError, match=f"127.0.0.1:{closed_port}"):
        _client().queue_state(_endpoint(closed_port), "L1", long_format=False)


@pytest.mark.parametrize("queue", ["", "L 1", "L1\n", "x" * 32, "L" + chr(0xE4) + "1"])
def test_an_invalid_queue_name_is_refused_before_connecting(closed_port: int, queue: str) -> None:
    # A closed port: had the client connected, it would raise DeviceUnavailableError instead.
    endpoint = _endpoint(closed_port)

    with pytest.raises(ValueError, match="queue name") as state_error:
        _client().queue_state(endpoint, queue, long_format=False)
    with pytest.raises(ValueError, match="queue name") as submit_error:
        _client().submit(endpoint, queue, _JOB)

    assert type(state_error.value) is ValueError
    assert type(submit_error.value) is ValueError


def test_submit_sends_the_data_file_first_then_the_control_file() -> None:
    with FakeLpdServer() as server:
        _client().submit(_endpoint(server.port), "L2", _JOB)
        assert server.finished.wait(_WAIT)

    assert bytes(server.received) == _submit_bytes(b"L2", _JOB, _CONTROL)


def test_submit_streams_a_job_larger_than_one_chunk_unchanged() -> None:
    job = PrintJob(data=bytes(range(256)) * 1000, name="report", user="alice", client_host="ws1")

    with FakeLpdServer() as server:
        _client().submit(_endpoint(server.port), "L1", job)
        assert server.finished.wait(_WAIT)

    assert bytes(server.received) == _submit_bytes(b"L1", job, _CONTROL)


def test_the_default_job_number_is_three_digits_in_both_file_names() -> None:
    with FakeLpdServer() as server:
        LpdClient().submit(_endpoint(server.port), "L1", _JOB)
        assert server.finished.wait(_WAIT)

    received = bytes(server.received)
    data_header = received.split(b"\n")[1]
    tag = data_header[-6:-3]
    assert data_header.startswith(b"\x03") and data_header.endswith(b"ws1")
    assert tag.isdigit() and len(tag) == 3
    assert b" cfA" + tag + b"ws1\n" in received


@pytest.mark.parametrize(
    ("step", "name"),
    [
        (0, "receive-job command"),
        (1, "data file header"),
        (2, "data file"),
        (3, "control file header"),
        (4, "control file"),
    ],
)
def test_a_non_zero_acknowledgement_names_the_refused_step(step: int, name: str) -> None:
    with FakeLpdServer(acks={step: b"\x01"}) as server:
        with pytest.raises(DeviceResponseError, match=rf"refused the {name}: acknowledgement b'\\x01'"):
            _client().submit(_endpoint(server.port), "L1", _JOB)
        assert server.finished.wait(_WAIT)


def test_a_refused_receive_job_command_is_a_queue_refusal_with_nothing_sent() -> None:
    with FakeLpdServer(acks={0: b"\x01"}) as server:
        with pytest.raises(QueueRefusedError, match="refused the receive-job command") as caught:
            _client().submit(_endpoint(server.port), "L1", _JOB)
        assert server.finished.wait(_WAIT)

    assert isinstance(caught.value, DeviceResponseError)
    assert bytes(server.received) == b"\x02L1\n"


@pytest.mark.parametrize("step", [1, 2, 3, 4])
def test_a_refusal_after_the_receive_job_command_is_not_a_queue_refusal(step: int) -> None:
    with FakeLpdServer(acks={step: b"\x01"}) as server:
        with pytest.raises(DeviceResponseError) as caught:
            _client().submit(_endpoint(server.port), "L1", _JOB)
        assert server.finished.wait(_WAIT)

    assert not isinstance(caught.value, QueueRefusedError)


def test_a_device_closing_before_any_answer_is_unavailable() -> None:
    with FakeLpdServer(acks={0: b""}) as server:
        with pytest.raises(DeviceUnavailableError, match="receive-job command"):
            _client().submit(_endpoint(server.port), "L1", _JOB)
        assert server.finished.wait(_WAIT)

    assert bytes(server.received) == b"\x02L1\n"


def test_a_device_closing_after_it_answered_is_a_response_error() -> None:
    with FakeLpdServer(acks={1: b""}) as server:
        with pytest.raises(DeviceResponseError, match="broke off during the data file header"):
            _client().submit(_endpoint(server.port), "L1", _JOB)
        assert server.finished.wait(_WAIT)


def test_a_device_hanging_up_while_the_data_is_sent_is_a_response_error() -> None:
    # Large enough that the client is still writing when the reset arrives; whether sendall or
    # the following acknowledgement read sees it, both belong to the data-file step.
    job = PrintJob(data=b"D" * (4 * 1024 * 1024), client_host="ws1")

    with FakeLpdServer(hang_up_before_data=True) as server:
        with pytest.raises(DeviceResponseError, match="broke off during the data file:"):
            _client().submit(_endpoint(server.port), "L1", job)
        assert server.finished.wait(_WAIT)


def test_a_device_that_withholds_the_data_files_acknowledgement_says_so_after_the_timeout() -> None:
    # A PS301 with no printer ready takes the whole job and keeps the connection open, but does
    # not acknowledge the data file (measured): nothing broke, so the message must not say so.
    with (
        FakeLpdServer(withhold_data_ack=True) as server,
        pytest.raises(
            DeviceResponseError,
            match=r"no acknowledgement of the data file within .* s; the print server holds it back while no",
        ),
    ):
        _client().submit(_endpoint(server.port, timeout=_SHORT_TIMEOUT), "L1", _JOB)

    assert bytes(server.received).endswith(b"".join(_JOB.data.pieces()) + b"\x00")


def test_a_device_that_stops_taking_the_data_times_out_while_it_is_sent() -> None:
    # Discriminates on Windows only: it accepts one send call of any size whole, so a job handed
    # to a single sendall "succeeds" there at once and the timeout comes from the acknowledgement
    # read instead. Linux and macOS block once the buffers fill, whichever way the job is split.
    job = PrintJob(data=b"D" * (32 * 1024 * 1024), client_host="ws1")

    with (
        FakeLpdServer(stall_before_data=True) as server,
        pytest.raises(DeviceResponseError, match=r"broke off during the data file: .* while sending$"),
    ):
        _client().submit(_endpoint(server.port, timeout=_SHORT_TIMEOUT), "L1", job)

    assert server.finished.wait(_WAIT)


def test_a_silent_acknowledgement_says_the_wait_for_the_reply_timed_out() -> None:
    with FakeLpdServer(silent=True) as server:
        with pytest.raises(DeviceUnavailableError, match=r": .* while waiting for the reply$"):
            _client().submit(_endpoint(server.port, timeout=_SHORT_TIMEOUT), "L1", _JOB)
        assert server.finished.wait(_WAIT)


def test_submit_on_a_silent_device_is_unavailable() -> None:
    with FakeLpdServer(silent=True) as server:
        with pytest.raises(DeviceUnavailableError, match="did not answer the receive-job command"):
            _client().submit(_endpoint(server.port, timeout=_SHORT_TIMEOUT), "L1", _JOB)
        assert server.finished.wait(_WAIT)

    assert bytes(server.received) == b"\x02L1\n"


def test_an_empty_job_is_refused_before_connecting(closed_port: int) -> None:
    with pytest.raises(ValueError, match="at least one byte") as error:
        _client().submit(_endpoint(closed_port), "L1", PrintJob(data=b""))

    assert type(error.value) is ValueError


@pytest.mark.parametrize("number", [-1, 1000])
def test_a_job_number_outside_0_to_999_is_refused(closed_port: int, number: int) -> None:
    with pytest.raises(ValueError, match="outside 0-999"):
        LpdClient(job_number=lambda: number).submit(_endpoint(closed_port), "L1", _JOB)


# Streaming sources ------------------------------------------------------------

#: More than one 64 KiB piece, and not a multiple of it.
_BIG = bytes(range(256)) * 700


def _job_of(data: PrintData) -> PrintJob:
    return PrintJob(data=data, name="report", user="alice", client_host="ws1")


def _file(tmp_path: Path, content: bytes) -> Path:
    path = tmp_path / "job.prn"
    path.write_bytes(content)
    return path


class _Submitted(NamedTuple):
    """What one submit returned and what the server received on the wire."""

    sent: int
    received: bytes


def _submit(job: PrintJob, **client: Callable[[], IO[bytes]]) -> _Submitted:
    with FakeLpdServer() as server:
        sent = LpdClient(job_number=lambda: 42, **client).submit(_endpoint(server.port), "L1", job)
        assert server.finished.wait(_WAIT)
    return _Submitted(sent=sent, received=bytes(server.received))


def test_submit_returns_the_size_of_the_data_file_it_sent() -> None:
    assert _submit(_JOB).sent == len(b"%!PS\nshowpage\n")


def test_a_job_from_a_path_is_sent_as_its_file_holds_it(tmp_path: Path) -> None:
    sent, received = _submit(_job_of(PrintData.from_path(_file(tmp_path, _BIG))))

    assert sent == len(_BIG)
    assert received == _submit_bytes(b"L1", _BIG, _CONTROL)


def test_a_job_from_an_open_regular_file_is_sent_without_spooling(tmp_path: Path) -> None:
    def no_spool() -> IO[bytes]:
        raise AssertionError("a regular file knows its size and must not be spooled")

    with _file(tmp_path, _BIG).open("rb") as stream:
        sent, received = _submit(_job_of(PrintData.from_stream(stream)), spool=no_spool)

    assert sent == len(_BIG)
    assert received == _submit_bytes(b"L1", _BIG, _CONTROL)


def test_a_job_from_a_pipe_is_spooled_first_then_sent_with_its_size() -> None:
    spools: list[IO[bytes]] = []

    with contextlib.ExitStack() as files, pipe_with(_BIG) as reader:

        def spool() -> IO[bytes]:
            spools.append(files.enter_context(tempfile.TemporaryFile()))
            return spools[-1]

        sent, received = _submit(_job_of(PrintData.from_stream(reader)), spool=spool)
        assert len(spools) == 1
        assert spools[0].closed

    assert sent == len(_BIG)
    assert received == _submit_bytes(b"L1", _BIG, _CONTROL)


def test_an_empty_pipe_is_refused_before_connecting() -> None:
    with (
        FakeLpdServer() as server,
        pipe_with(b"") as reader,
        pytest.raises(ValueError, match="at least one byte") as error,
    ):
        _client().submit(_endpoint(server.port), "L1", _job_of(PrintData.from_stream(reader)))

    assert type(error.value) is ValueError
    assert not server.accepted


def test_an_empty_file_is_refused_before_connecting(tmp_path: Path) -> None:
    with FakeLpdServer() as server, pytest.raises(ValueError, match="at least one byte"):
        _client().submit(_endpoint(server.port), "L1", _job_of(PrintData.from_path(_file(tmp_path, b""))))

    assert not server.accepted


def test_a_spool_that_cannot_be_created_fails_before_connecting_and_names_tmpdir() -> None:
    def full_disk() -> IO[bytes]:
        raise OSError(errno.ENOSPC, "No space left on device")

    with FakeLpdServer() as server, pipe_with(_BIG) as reader:
        client = LpdClient(job_number=lambda: 42, spool=full_disk)
        with pytest.raises(SpoolError, match=r"No space left on device.*nothing was sent.*TMPDIR"):
            client.submit(_endpoint(server.port), "L1", _job_of(PrintData.from_stream(reader)))

    assert not server.accepted


def test_a_spool_that_cannot_be_written_fails_before_connecting(tmp_path: Path) -> None:
    read_only = _file(tmp_path, b"")

    def unwritable() -> IO[bytes]:
        return read_only.open("rb")

    with FakeLpdServer() as server, pipe_with(_BIG) as reader:
        client = LpdClient(job_number=lambda: 42, spool=unwritable)
        with pytest.raises(SpoolError, match=r"nothing was sent"):
            client.submit(_endpoint(server.port), "L1", _job_of(PrintData.from_stream(reader)))

    assert not server.accepted


def test_a_file_that_shrank_after_its_size_was_read_stops_without_the_end_of_file_byte(tmp_path: Path) -> None:
    path = _file(tmp_path, _BIG)
    job = _job_of(PrintData.from_path(path))
    path.write_bytes(_BIG[:1000])

    with FakeLpdServer() as server:
        with pytest.raises(PrintSourceChangedError, match=rf"shrank.*1000 of the {len(_BIG)} announced bytes"):
            _client().submit(_endpoint(server.port), "L1", job)
        assert server.finished.wait(_WAIT)

    header = b"\x02L1\n\x03" + str(len(_BIG)).encode() + b" dfA042ws1\n"
    assert bytes(server.received) == header + _BIG[:1000]


def test_a_file_that_grew_after_its_size_was_read_sends_only_the_announced_bytes(tmp_path: Path) -> None:
    path = _file(tmp_path, _BIG)
    job = _job_of(PrintData.from_path(path))
    path.write_bytes(_BIG + b"more than announced")

    with FakeLpdServer() as server:
        with pytest.raises(PrintSourceChangedError, match=rf"grew.*all {len(_BIG)} announced bytes"):
            _client().submit(_endpoint(server.port), "L1", job)
        assert server.finished.wait(_WAIT)

    header = b"\x02L1\n\x03" + str(len(_BIG)).encode() + b" dfA042ws1\n"
    assert bytes(server.received) == header + _BIG
