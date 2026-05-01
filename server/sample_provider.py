from __future__ import annotations

import csv
import os
import random
from collections import deque
from threading import Lock
from pathlib import Path

FALLBACK_ESSAYS = [
  """School uniforms remain one of the most debated policies in modern education. I believe schools should require uniforms because they reduce social pressure, improve focus, and help build a stronger sense of community. Although some students argue that uniforms limit self-expression, the benefits to learning and school culture are greater.

First, uniforms reduce the visible differences between students from different economic backgrounds. When everyone dresses in a similar way, there is less pressure to wear expensive brands or copy changing fashion trends. As a result, students can spend more energy thinking about classwork instead of appearance. This creates a calmer environment where students feel less judged by one another.

Second, uniforms can support discipline and concentration. A consistent dress code signals that school is a place for learning and responsibility. Teachers often report fewer dress-code conflicts when uniforms are used, which saves time and reduces distractions during the school day. In that kind of setting, students are more likely to take school seriously.

Finally, uniforms can strengthen school identity. When students wear the same colors or emblem, they often feel connected to a shared purpose. Sports teams use uniforms for a similar reason: they encourage unity and pride. Schools can benefit from that same sense of belonging.

In conclusion, uniforms are not a perfect solution, but they can make schools fairer, more focused, and more united. For these reasons, I believe school uniforms are a practical policy that can improve the educational experience for many students.""",
  """Public libraries deserve more support because they strengthen education, digital access, and community life. Some people assume libraries matter less now that information is available online, but that view ignores how many families still depend on shared public resources.

To begin with, libraries help students who need quiet places to read, study, and finish assignments. Not every home provides enough space or internet access for focused schoolwork. A library offers both, and it does so without asking families to pay a fee every time they walk in.

Libraries also reduce the digital divide. Many people use them to apply for jobs, print documents, learn software skills, or access reliable information. Without those services, adults looking for work and students completing projects would face unnecessary barriers.

In addition, libraries create a sense of belonging. They host reading programs, workshops, discussion groups, and local events that bring together people of different ages and backgrounds. Those programs turn libraries into active civic spaces rather than silent buildings filled only with shelves.

For these reasons, communities should continue funding public libraries. They remain practical, inclusive, and deeply valuable in everyday life."""
]


def _project_root() -> Path:
  return Path(__file__).resolve().parents[1]


def _candidate_paths() -> list[Path]:
  env_path = os.getenv("ESSAY_GRADER_SAMPLE_PATH")
  paths: list[Path] = []
  if env_path:
    paths.append(Path(env_path))

  project_root = _project_root()
  paths.extend(
    [
      project_root / "training" / "data" / "essay_training_processed.csv",
      project_root / "training" / "data" / "asap_plus_plus.csv",
      project_root / "training" / "data" / "asap_aes.tsv"
    ]
  )
  return paths


def _essay_column(fieldnames: list[str] | None) -> str | None:
  if not fieldnames:
    return None

  normalized = {name.lower(): name for name in fieldnames}
  for candidate in ("essay", "essay_text", "full_text", "text"):
    if candidate in normalized:
      return normalized[candidate]
  return None


def _read_essays(path: Path) -> list[str]:
  delimiter = "\t" if path.suffix.lower() == ".tsv" else ","
  essays: list[str] = []

  with path.open("r", encoding="utf-8", errors="ignore", newline="") as handle:
    reader = csv.DictReader(handle, delimiter=delimiter)
    essay_key = _essay_column(reader.fieldnames)
    if essay_key is None:
      return []

    for row in reader:
      essay = str(row.get(essay_key, "")).strip()
      if len(essay.split()) < 20:
        continue
      essays.append(essay)

  # Preserve source order while removing duplicates from merged training exports.
  return list(dict.fromkeys(essays))


class SampleEssayProvider:
  def __init__(self) -> None:
    self._lock = Lock()
    self._loaded = False
    self._essays: list[str] = []
    self._queue: deque[str] = deque()
    self._source_path = "fallback"
    self._last_essay: str | None = None

  def _ensure_loaded(self) -> None:
    if self._loaded:
      return

    for candidate in _candidate_paths():
      if not candidate.exists():
        continue

      essays = _read_essays(candidate)
      if essays:
        self._essays = essays
        self._source_path = str(candidate)
        break

    if not self._essays:
      self._essays = FALLBACK_ESSAYS[:]
      self._source_path = "fallback"

    self._reshuffle()
    self._loaded = True

  def _reshuffle(self) -> None:
    shuffled = self._essays[:]
    random.shuffle(shuffled)

    if self._last_essay is not None and len(shuffled) > 1 and shuffled[0] == self._last_essay:
      shuffled[0], shuffled[1] = shuffled[1], shuffled[0]

    self._queue = deque(shuffled)

  def get_sample(self) -> dict[str, object]:
    with self._lock:
      self._ensure_loaded()
      if not self._queue:
        self._reshuffle()

      essay = self._queue.popleft()
      self._last_essay = essay

      return {
        "essay": essay,
        "word_count": len(essay.split()),
        "pool_size": len(self._essays),
        "source_path": self._source_path
      }


sample_essay_provider = SampleEssayProvider()

