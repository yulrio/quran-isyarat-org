# allowlist sanitiser for log text, applied at display time (stored data is untouched)
import re
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit
from markupsafe import Markup

ALLOWED_TAGS = {'a', 'b', 'blockquote', 'br', 'code', 'del', 'div', 'em', 'h1', 'h2', 'h3', 'h4',
                'h5', 'h6', 'hr', 'i', 'ins', 'li', 'mark', 'ol', 'p', 'pre', 's', 'small', 'span',
                'strike', 'strong', 'sub', 'sup', 'u', 'ul'}
VOID_TAGS = {'br', 'hr'}
# the content of these is dropped too, not only the tag
DROP_TAGS = {'iframe', 'math', 'noscript', 'object', 'script', 'style', 'svg', 'template', 'textarea', 'title'}
SAFE_SCHEMES = {'http', 'https', 'mailto'}

def safe_href(value):
  # browsers ignore tabs and newlines inside a URL, so remove them before checking
  url = re.sub(r'[\x00-\x20\x7f]', '', value or '')
  try:
    scheme = urlsplit(url).scheme.lower()
  except ValueError:
    return None
  return url if scheme in SAFE_SCHEMES else None

class Sanitizer(HTMLParser):
  def __init__(self):
    super().__init__(convert_charrefs=True)
    self.parts = []
    self.open_tags = []
    self.dropping = []

  def handle_starttag(self, tag, attrs):
    if tag in DROP_TAGS:
      self.dropping.append(tag)
    if self.dropping or tag not in ALLOWED_TAGS:
      return
    extra = ''
    if tag == 'a':
      # attributes are all dropped, except a checked link target
      href = safe_href(dict(attrs).get('href'))
      if href:
        extra = f' href="{escape(href)}" rel="noopener noreferrer"'
    self.parts.append(f'<{tag}{extra}>')
    if tag not in VOID_TAGS:
      self.open_tags.append(tag)

  def handle_endtag(self, tag):
    if self.dropping:
      if tag == self.dropping[-1]:
        self.dropping.pop()
      return
    # stray end tags are ignored, so a log cannot close the page around it
    if tag not in self.open_tags:
      return
    while self.open_tags:
      current = self.open_tags.pop()
      self.parts.append(f'</{current}>')
      if current == tag:
        break

  def handle_data(self, data):
    if not self.dropping:
      self.parts.append(escape(data))

  def result(self):
    closing = [f'</{tag}>' for tag in reversed(self.open_tags)]
    return ''.join(self.parts + closing)

def safe_html(value):
  if value is None:
    return Markup('')
  parser = Sanitizer()
  try:
    parser.feed(str(value))
    parser.close()
  except (AssertionError, ValueError):
    # html.parser can give up on broken markup: show it as plain text
    return Markup(escape(str(value)))
  return Markup(parser.result())
