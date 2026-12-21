import msvcrt

from pathlib import Path


class ProductionLock:

    def __init__(self, path):

        self.path = Path(path)

        self.handle = None

    def acquire(self):

        if self.handle is not None:

            raise RuntimeError(
                "Production lock already acquired"
            )

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        handle = self.path.open("a+b")

        try:

            handle.seek(0, 2)

            if handle.tell() == 0:

                handle.write(b"\0")

                handle.flush()

            handle.seek(0)

            msvcrt.locking(
                handle.fileno(),
                msvcrt.LK_NBLCK,
                1
            )

        except OSError as error:

            handle.close()

            raise RuntimeError(
                "Another production instance holds the lock"
            ) from error

        except Exception:

            handle.close()

            raise

        self.handle = handle

        return self

    def release(self):

        if self.handle is None:

            return

        handle = self.handle

        self.handle = None

        try:

            handle.seek(0)

            msvcrt.locking(
                handle.fileno(),
                msvcrt.LK_UNLCK,
                1
            )

        finally:

            handle.close()

    def __enter__(self):

        return self.acquire()

    def __exit__(self, exc_type, exc_value, traceback):

        self.release()
