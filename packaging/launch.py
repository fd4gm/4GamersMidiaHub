import sys

if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--verify-release':
        from midiahub.release_check import verify
        sys.exit(verify(sys.argv[2]))
    from midiahub.__main__ import main
    sys.exit(main())
