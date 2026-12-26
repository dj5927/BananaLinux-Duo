# SPDX-License-Identifier: MIT
import errno
import http.client
import urllib.error


class InterruptedTransfer(OSError):
    """Transient remote failure. Never raised by the local SD writer."""


def remote(operation, *args):
    try:
        return operation(*args)
    except urllib.error.HTTPError as error:
        error.close()
        if error.code not in (502, 503, 504):
            raise
        raise InterruptedTransfer('temporary GitHub error') from error
    except urllib.error.URLError as error:
        if not isinstance(error.reason, (TimeoutError, ConnectionResetError, ConnectionAbortedError)):
            raise
        raise InterruptedTransfer('temporary connection error') from error
    except (TimeoutError, ConnectionResetError, ConnectionAbortedError,
            http.client.IncompleteRead, http.client.RemoteDisconnected) as error:
        raise InterruptedTransfer('interrupted response') from error
    except http.client.HTTPException as error:
        raise ValueError('invalid remote response') from error


def describe_failure(error, korean):
    reason = str(error).lower()
    if isinstance(error, urllib.error.HTTPError):
        pair = (f'GitHub 응답 오류 HTTP {error.code}', f'GitHub HTTP {error.code}')
    elif isinstance(error, ssl.SSLError) or isinstance(getattr(error,'reason',None),ssl.SSLError):
        pair = ('보안 연결 실패. 날짜와 시간을 확인하세요', 'TLS failed. Check date and time')
    elif isinstance(error, (InterruptedTransfer, urllib.error.URLError, ConnectionError, TimeoutError)):
        pair = ('연결이 끊겼습니다. Wi-Fi 확인 후 다시 시도하세요', 'Connection lost. Check Wi-Fi and retry')
    elif getattr(error,'errno',None)==errno.ENOSPC or 'not enough space' in reason:
        pair = ('SD 카드 여유 공간 부족', 'Not enough SD card space')
    elif 'external card changed' in reason or getattr(error,'errno',None) in (errno.EIO,errno.EROFS,errno.ENODEV):
        pair = ('SD 카드 연결 또는 쓰기 상태 확인 필요', 'Check SD card connection and write access')
    elif 'bad resumed range' in reason:
        pair = ('이어받기 위치 불일치', 'Incorrect download range')
    elif 'signature' in reason or 'checksum' in reason or 'digest' in reason or 'sha256' in reason:
        pair = ('업데이트 서명 또는 무결성 확인 실패', 'Signature or integrity check failed')
    else:
        pair = ('업데이트를 확인할 수 없습니다', 'Update verification failed')
    return pair[0 if korean else 1]


class DirectHTTP(HTTP):
    archive_limit = F.feed.MAX_ARCHIVE

    def transfer(self,url,path,total,progress):
        for attempt in range(3):
            try:
                return super().transfer(url,path,total,progress)
            except InterruptedTransfer:
                if attempt == 2:
                    raise
                # Keep the same selected URL. Recheck the SD witness and
                # cancellation token even during the bounded backoff.
                for _ in range(5 << attempt):
                    progress('downloading '+str(path.stat().st_size)+' '+str(total))
                    time.sleep(0.1)
