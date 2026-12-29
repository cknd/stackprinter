from io import StringIO

import pytest

import stackprinter


def capture(payload, hidden):
    try:
        if payload is not hidden and payload is not None:
            raise ValueError('original error')
    except ValueError as exc:
        return exc


@pytest.mark.parametrize('style', ['plaintext', 'darkbg'])
def test_preprocess_visible_values(style):
    payload = {'token': 'private-content', 'count': 3}
    seen = []

    def without_token(value):
        seen.append(value)
        return {k: v for k, v in value.items() if k != 'token'}

    exc = capture(payload, object())
    text = stackprinter.format(exc, style=style, suppressed_vars=['^hidden$'],
                               preprocess_value=without_token)
    assert seen == [payload]
    assert "'count': 3" in text
    assert 'private-content' not in text
    assert 'hidden = *****' in text
    assert 'private-content' in stackprinter.format(exc)


def test_preprocess_failure_hides_value_and_keeps_traceback():
    def failing(value):
        raise ValueError('callback failed on %r' % value)

    output = StringIO()
    stackprinter.show(capture('private-content', 42), file=output,
                      preprocess_value=failing)
    text = output.getvalue()
    assert 'payload = *****' in text
    assert 'private-content' not in text
    assert 'callback failed' not in text
    assert 'ValueError: original error' in text


def test_preprocess_unresolved_attribute():
    rendered = []

    class Record:
        def __repr__(self):
            rendered.append(self)
            return 'private-content'

    record = Record()
    try:
        record.missing
    except AttributeError as exc:
        text = stackprinter.format(
            exc, source_lines=1, show_vals='line',
            preprocess_value=lambda value: 'filtered' if value is record else value)
    assert not rendered
    assert 'private-content' not in text
    assert 'AttributeError' in text
    assert "record = 'filtered'" in text


def test_preprocess_current_stack():
    payload = object()

    def replace(value):
        return 'replacement' if value is payload else value

    def current_stack(argument):
        return stackprinter.format_current_stack(preprocess_value=replace)

    assert "argument = 'replacement'" in current_stack(payload)


def test_omitted_variables_are_not_preprocessed():
    seen = []
    stackprinter.format(capture(1, 2), show_vals=False, preprocess_value=seen.append)
    assert seen == []
