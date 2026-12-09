"""Compatibility imports; implementation lives in development.fixtures."""
from ctf.development.fixtures.capture import Session, submit_login, capture, main

__all__ = ['Session', 'submit_login', 'capture', 'main']

if __name__ == "__main__":
    main()
