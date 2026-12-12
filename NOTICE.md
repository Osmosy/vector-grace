# NOTICE: происхождение материалов

## Методика

GRACE (Graph-RAG Anchored Code Engineering) — методика Владимира Иванова (канал «AI Projects», @turboplanner). Этот репозиторий — неофициальная подборка по его публичным постам и статьям. Автор в репозитории не участвует и заявляет, что не ведёт открытых GitHub-проектов с GRACE. Пересказы его постов в `references/` помечены как «эссе автора» и не являются его текстами в редакции автора.

## Навыки `skills/grace/*`

Навыки происходят от общественной реализации **osovv/grace-marketplace** (<https://github.com/osovv/grace-marketplace>, лицензия MIT, автор osovv) и рассчитаны на её CLI `@osovv/grace-cli` (`grace lint`, `grace module find`, `grace file show`). В этом репозитории они переработаны и дополнены.

Лицензия MIT требует сохранять уведомление об авторских правах и текст лицензии во всех копиях или существенных частях кода. Ниже — дословный текст `LICENSE` из osovv/grace-marketplace (коммит `70f5ec4`, 2026-09-24); тот же текст лежит отдельным файлом [licenses/grace-marketplace-LICENSE](licenses/grace-marketplace-LICENSE). Правообладатель в нём указан как «GRACE Framework Contributors».

```text
MIT License

Copyright (c) 2026 GRACE Framework Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Код этого репозитория

`registry/`, `experiments/`, `tools/grace7/`, `tools/rubric/` (включая стартовую библиотеку битых идей) написаны в этом репозитории и не являются кодом автора методики или osovv.
