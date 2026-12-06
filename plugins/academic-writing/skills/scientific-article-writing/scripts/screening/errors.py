"""The usage error of the screening agreement: a file it cannot use (unreadable, bad header,
unknown decision, duplicate id, malformed PRISMA counts). screening_agreement.main turns it into
exit status 2."""


class ScreeningInputError(Exception):
    pass
