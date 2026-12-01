# Community Bakery Coursework — EMATM0048 SDPA

## Component 1: Community Bakery Simulation

### Requirements

Python 3.11 or later. No external packages are needed to run the simulation or its tests.

### Running the simulation

Start an interactive trading session:
```sh
python main.py
```

Replay a scenario from file and write out the weekly results:
```sh
python main.py --scenario data/example.json --decisions data/example_decisions.json --output output/run.json
```

### Running the tests

Run the supplied public tests together with the student regression suite:
```sh
python -m unittest discover -s tests -v
```

Run the supplied Stage 2 tests once Stage 2 has been implemented:
```sh
python -m unittest discover -s tests_stage2 -v
```

### Design overview

The simulation keeps calculation and presentation strictly apart. `Bakery` is the only class holding mutable simulation state — cash, stock and history — and it knows nothing about the terminal or about files. It delegates outward wherever a responsibility doesn't belong to it directly: `Stock` owns ingredient quantities and spoilage, `OrderBook` owns the collection of advance orders, and `validation.py` owns the job of checking a decision's shape before `Bakery` ever touches it.

Inside `Bakery.step()`, the method is broken into small private helpers, each doing one job: `_process_due_orders` works out which advance orders can be tentatively fulfilled, `_walk_in_requirements` works out what a decision's walk-in sales would consume, `_apply_losses_and_purchases` handles spoilage and purchasing, and `_commit_week` is the single place where real state actually changes. Every validation check that could still reject the week runs before `_commit_week` is reached, so a rejected decision — whether from bad walk-in sales, an unaffordable purchase, or anything else — never leaves a partial trace in stock, cash or order status.

`Order` and `OrderBook` follow the same idea on a smaller scale: `Order` only knows how to validate and track one order's own fields and status, while `OrderBook` is responsible for the batch as a whole — checking for duplicates, checking collection weeks against the simulation's duration, and handing back the orders due in a given week already sorted by ID.

`replay.py` and `main.py` are the only two modules that touch files or the terminal. They reach the simulation purely through `Bakery`'s public methods and never inspect or change its internals directly.

### Main responsibilities

| Module | Responsibility |
|---|---|
| `bakery.py` | Runs one trading week end to end: assesses due orders, validates walk-in sales, applies spoilage and purchases, and writes the week's outcome |
| `stock.py` | Stores ingredient quantities and works out weekly spoilage |
| `product.py` / `ingredient.py` / `recipeitem.py` | Fixed catalogue data describing recipes, prices, capacities and loss rates |
| `validation.py` | Checks the shape and ranges of constructor and decision inputs |
| `order.py` | One advance order's own fields, validation and status |
| `orderbook.py` | Validates a batch of advance orders and reports which are due in a given week |
| `replay.py` | Loads scenario and decision JSON files, runs a full simulation, and returns the resulting weekly records |
| `main.py` | The command-line entry point for both interactive trading and file replay |

Detailed behaviour of individual methods — parameters, return values and edge cases — is documented in each one's own docstring rather than repeated here.

---

## Component 2: Data Analytics

### Requirements

Python 3 with `pandas`, `numpy`, `matplotlib`, and any additional libraries named at the top of the notebook.

### Running the notebook

```sh
jupyter notebook component2/analysis.ipynb
```

Run the cells in order from top to bottom. The data-collection step needs network access to re-run from scratch; the collected data is also saved to `component2/dataset.csv` so the remaining steps can be rerun offline against that file.

### Contents

The notebook follows five steps, with code and its Markdown explanation placed together under each one: collecting the dataset, cleaning and preparing it, exploring it, answering one detailed question with supporting sub-questions, and a closing summary with ideas for future work.

### Authorship

All code and analysis in `component2/analysis.ipynb` was written by me for this assessment.