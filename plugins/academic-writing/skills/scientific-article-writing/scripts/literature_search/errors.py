"""The usage error of the literature search: input it cannot use (a library, cache or output file,
an identifier, a work OpenAlex does not know). search_literature.main turns it into exit status 2."""


class SearchInputError(Exception):
    pass
