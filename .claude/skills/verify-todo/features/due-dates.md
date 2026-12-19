# Due dates

Dated todos sort first, soonest at the top, and unfinished ones past their date are marked overdue.

## Sub-features

- `due-order` lists dated todos by date, then undated ones. Todos with the same date, or with none, go by [priority](./priorities.md), then in the order they were added.
- `due-overdue` marks an unfinished todo whose date has passed.
- `due-done` drops the mark once the todo is done.

## How to get to it (user POV)

- Pick a date next to the title box when adding. The list at `/` shows the result.

## Driving it with curl

Preconditions: a fresh instance.

- **Seed.** Add four todos in this order:
  - `curl -si "$URL/add" -d 'title=undated'`
  - `curl -si "$URL/add" -d 'title=future&due_date=2099-01-31'`
  - `curl -si "$URL/add" -d 'title=past&due_date=2000-01-01'`
  - `curl -si "$URL/add" -d "title=today&due_date=$(date +%F)"`
- **Order.** `curl -s "$URL/" | grep 'class="title"'` lists past, today, future, undated.
- **Overdue.** Only `past` shows `(overdue)`, and only its `<li>` has class `overdue`.
- **Done.** `curl -si -X POST "$URL/toggle/3"` ticks `past`. `(overdue)` is gone from the page.
- **Proof.** Save the page before and after the tick, plus a screenshot of each.

## Gotchas

- A todo due today is not overdue.
- "Today" is the server's local date, so a run across midnight can change the result.
- The red overdue text is CSS. Use a screenshot to prove it.
