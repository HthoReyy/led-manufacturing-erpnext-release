"""Daily demand forecast by Seasonal Naive or PPC-WLS. No Frappe dependency.

PPC-WLS follows sections 3.3 and 3.4 of the paper: four pooled LightGBM Poisson models are trained
independently on 1, 7, 14 and 28 day blocks, twelve later origins give the error variance of each
node, and the constrained projection joins the 35 forecasts into one daily path.

Time order, so that no step sees its own future:

    training | 12 calibration origins | 84 validation days | origin | forecast

Adaptation: there are three series instead of 200, so training origins advance by one day, not
seven. M5-only predictors (store, state, SNAP) do not exist here. The calendar events of M5 become the
holidays of the factory calendar, which are known in advance: the share of holidays in the block, in
the 21 days after it (stocking up before Tet) and in the 21 days before it (the slow restart).
The delta is fixed at 0.05; the selective policy of section 3.6 needs large demand groups and is not implemented.
"""
from datetime import timedelta

import numpy as np

from led_planning.engine.reconciliation import HORIZON, S, ppc_wls, protection_scale, variance_weights

METHODS = ("PPC-WLS", "Seasonal Naive")
# Block size: (lags, rolling windows), both counted in blocks of that size.
LEVELS = {
    1: ((1, 7, 14, 28, 56), (7, 14, 28, 56)),
    7: ((1, 2, 4, 8, 13), (4, 8, 13)),
    14: ((1, 2, 4, 6), (2, 4, 6)),
    28: ((1, 2, 3, 6), (2, 3, 6)),
}
PARAMS = {
    "objective": "poisson", "learning_rate": 0.04, "num_leaves": 31, "min_data_in_leaf": 60, "bagging_fraction": 0.85,
    "bagging_freq": 1, "feature_fraction": 0.85, "lambda_l1": 0.1, "lambda_l2": 1.0, "seed": 20261221,
    "deterministic": True, "force_row_wise": True, "num_threads": 2, "verbosity": -1,
}
TREES, TRAINING_DAYS, STOPPING_DAYS, RECENT = 500, 730, 84, 52
CALIBRATION, SPACING, VALIDATION = 12, 7, 84
REVIEW_DAYS, LEAD_DAYS, DELTA = 7, 7, 0.05
PROTECTION = REVIEW_DAYS + LEAD_DAYS
HELD_OUT = HORIZON + (CALIBRATION - 1) * SPACING + VALIDATION
MIN_HISTORY = HELD_OUT + 6 * 28 + STOPPING_DAYS + 180


class ForecastError(ValueError):
    pass


def seasonal_naive(series, horizon):
    """Repeat the last seven observed days."""
    if len(series) < 7:
        raise ForecastError("Seasonal Naive needs at least 7 days of history.")
    return np.resize(np.asarray(series, float)[-7:], horizon)


def calendar(holidays=()):
    """Number of holidays in [first, last), both ordinal days."""
    days = np.array(sorted({day.toordinal() for day in holidays}), dtype=np.int64)
    return lambda first, last: int(np.searchsorted(days, last) - np.searchsorted(days, first))


NO_HOLIDAYS = calendar()
EVENT_DAYS = 21


def _features(blocks, item, size, start, count=NO_HOLIDAYS):
    """Predictors of the block that follows `blocks`. `start` is the first day of that block."""
    lags, windows = LEVELS[size]
    recent = blocks[-RECENT:]
    positive = np.flatnonzero(recent > 0)
    row = [item, *(blocks[-lag] for lag in lags)]
    for window in windows:
        part = blocks[-window:]
        row += [part.mean(), part.std(), part.max(), (part == 0).mean()]
    row += [len(recent) - positive[-1] if positive.size else len(recent) + 1, recent.mean(),
            recent[positive].mean() if positive.size else 0.0]
    middle = start + timedelta(days=size // 2)
    for value, period in ((start.weekday(), 7), (middle.day, 31), (middle.timetuple().tm_yday, 365.25)):
        row += [np.sin(2 * np.pi * value / period), np.cos(2 * np.pi * value / period)]
    first = start.toordinal()
    row += [count(first, first + size) / size, count(first + size, first + size + EVENT_DAYS) / EVENT_DAYS, count(first - EVENT_DAYS, first) / EVENT_DAYS]
    return row


def _blocks(series, size):
    """Consecutive block totals that end at the last day of the series."""
    series = np.asarray(series, float)
    count = min(len(series) // size, max(RECENT, *LEVELS[size][0], *LEVELS[size][1]))
    return series[len(series) - count * size:].reshape(count, size).sum(axis=1)


def train(history, first_day, count=NO_HOLIDAYS):
    """Four independent models. `history` maps an item to daily quantities from first_day on."""
    import lightgbm

    models = {}
    for size, (lags, windows) in LEVELS.items():
        needed = max(*lags, *windows) * size
        rows, targets, ends = [], [], []
        for index, series in enumerate(history.values()):
            for origin in range(max(needed, len(series) - TRAINING_DAYS), len(series) - size + 1):
                rows.append(_features(_blocks(series[:origin], size), index, size, first_day + timedelta(days=origin), count))
                targets.append(series[origin:origin + size].sum())
                ends.append(origin + size)
        if not rows:
            raise ForecastError("PPC-WLS needs a longer history.")
        rows, targets, ends = np.array(rows), np.array(targets), np.array(ends)
        late = ends > ends.max() - STOPPING_DAYS
        # A block that overlaps the stopping period would show it to the training rows.
        early = ends <= ends.max() - STOPPING_DAYS - size + 1
        data = lightgbm.Dataset(rows[early], targets[early], categorical_feature=[0], free_raw_data=False)
        models[size] = lightgbm.train(PARAMS, data, TREES, valid_sets=[data.create_valid(rows[late], targets[late])],
                                      callbacks=[lightgbm.early_stopping(50, verbose=False)])
    return models


def base_forecasts(models, history, first_day, count=NO_HOLIDAYS):
    """35 node forecasts per item, each level predicted recursively by its own model."""
    levels = {}
    for size, model in models.items():
        blocks = [_blocks(series, size) for series in history.values()]
        day = first_day + timedelta(days=len(next(iter(history.values()))))
        for _ in range(HORIZON // size):
            values = model.predict(np.array([_features(b, i, size, day, count) for i, b in enumerate(blocks)]), num_threads=1)
            blocks = [np.append(b, max(0.0, v)) for b, v in zip(blocks, values)]
            day += timedelta(days=size)
        levels[size] = [b[-(HORIZON // size):] for b in blocks]
    return {item: np.concatenate([levels[size][i] for size in (28, 14, 7, 1)]) for i, item in enumerate(history)}


def _until(history, day):
    return {item: series[:day] for item, series in history.items()}


def _calibrate(models, history, first_day, end, count=NO_HOLIDAYS):
    """Node variances and the demand scale from twelve origins whose outcome is known at `end`."""
    errors, actuals = {i: [] for i in history}, {i: [] for i in history}
    for step in range(CALIBRATION):
        origin = end - HORIZON - step * SPACING
        for item, y_hat in base_forecasts(models, _until(history, origin), first_day, count).items():
            actual = history[item][origin:origin + HORIZON]
            errors[item].append(y_hat - S @ actual)
            actuals[item].append(actual)
    return {item: (variance_weights(errors[item]), protection_scale(actuals[item], PROTECTION)) for item in history}


def _project(models, calibration, history, first_day, horizon, count=NO_HOLIDAYS):
    """Reconciled daily path. Beyond 28 days each block continues from the previous one."""
    working, notes = dict(history), {item: {"fallback_blocks": 0, "bound_blocks": 0} for item in history}
    done = 0
    while done < horizon:
        for item, y_hat in base_forecasts(models, working, first_day, count).items():
            variance, scale = calibration[item]
            result = ppc_wls(y_hat, variance, y_hat[-HORIZON:], DELTA, PROTECTION, scale)
            notes[item]["fallback_blocks"] += result["fallback"]
            notes[item]["bound_blocks"] += result["active_bound"] != "none"
            working[item] = np.append(working[item], result["daily"])
        done += HORIZON
    return {item: series[len(history[item]):][:horizon] for item, series in working.items()}, notes


def wape(forecast, actual):
    total = float(np.sum(actual))
    return float(np.abs(np.asarray(forecast) - actual).sum() / total) if total else None


def weeks(series):
    """Totals of whole weeks."""
    series = np.asarray(series, float)
    return series[:len(series) // 7 * 7].reshape(-1, 7).sum(axis=1)


def window_error(forecast, actual, window=PROTECTION):
    """Error of the demand total over `window` days, for every window inside one 28-day forecast.

    The windows start on each day of a block whose window still ends in the block, so they cover
    horizons 1 to 28 as the plan does. Error = actual - forecast: positive when demand was higher.
    """
    forecast, actual = np.asarray(forecast, float), np.asarray(actual, float)
    errors = [actual[b + o:b + o + window].sum() - forecast[b + o:b + o + window].sum()
              for b in range(0, len(actual) - HORIZON + 1, HORIZON) for o in range(HORIZON - window + 1)]
    if not errors:
        return None
    errors = np.array(errors)
    return {"rmse": float(np.sqrt((errors ** 2).mean())), "bias": float(errors.mean()), "windows": len(errors), "days": window}


def demand_pattern(series, days=365):
    """ADI and CV² of the last year (Syntetos, Boylan and Croston, 2005), and the pattern they give."""
    values = np.asarray(series, float)[-days:]
    positive = values[values > 0]
    if positive.size < 2:
        return {"adi": None, "cv2": None, "pattern": "Unknown"}
    adi, cv2 = len(values) / positive.size, float(positive.var() / positive.mean() ** 2)
    pattern = ("Smooth" if cv2 < 0.49 else "Erratic") if adi < 1.32 else ("Intermittent" if cv2 < 0.49 else "Lumpy")
    return {"adi": adi, "cv2": cv2, "pattern": pattern}


def run(history, first_day, horizon, method="PPC-WLS", holidays=()):
    """Forecast `horizon` days after the last observation, with the error of both methods.

    history: {item: daily quantities}, all of the same length, starting on first_day.
    holidays: days of the factory calendar that are not weekly days off, also those in the forecast period.
    The error is WAPE over the three 28-day blocks of the 84 validation days, by day and by week, and the error of
    the demand over the protection window (R + L days), which the safety stock uses.
    """
    if method not in METHODS:
        raise ForecastError("Choose PPC-WLS or Seasonal Naive.")
    history = {item: np.asarray(series, float) for item, series in sorted(history.items())}
    lengths = {len(series) for series in history.values()}
    if not history or len(lengths) != 1 or horizon < 1:
        raise ForecastError("Every product needs demand history for the same days.")
    if any((~np.isfinite(s)).any() or (s < 0).any() for s in history.values()):
        raise ForecastError("Demand history must be finite and not negative.")
    length = lengths.pop()
    if method == "PPC-WLS" and length < MIN_HISTORY:
        raise ForecastError(f"PPC-WLS needs {MIN_HISTORY} days of history. Use Seasonal Naive.")
    count = calendar(holidays)
    models = calibration = None
    if length >= MIN_HISTORY:
        models = train(_until(history, length - HELD_OUT), first_day, count)
        calibration = _calibrate(models, history, first_day, length - VALIDATION, count)
    empty = lambda: {item: {"Seasonal Naive": None, "PPC-WLS": None} for item in history}
    errors, weekly, risk = empty(), empty(), empty()
    if length >= VALIDATION + 7:
        predicted = {name: {item: [] for item in history} for name in METHODS}
        for start in range(length - VALIDATION, length, HORIZON):
            past = _until(history, start)
            for item, series in past.items():
                predicted["Seasonal Naive"][item].append(seasonal_naive(series, HORIZON))
            if models:
                for item, path in _project(models, calibration, past, first_day, HORIZON, count)[0].items():
                    predicted["PPC-WLS"][item].append(path)
        for name, paths in predicted.items():
            for item, parts in paths.items():
                if parts:
                    path, actual = np.concatenate(parts), history[item][length - VALIDATION:]
                    errors[item][name] = wape(path, actual)
                    weekly[item][name] = wape(weeks(path), weeks(actual))
                    risk[item][name] = window_error(path, actual)
    notes = {}
    if method == "PPC-WLS":
        daily, notes = _project(models, calibration, history, first_day, horizon, count)
    else:
        daily = {item: seasonal_naive(series, horizon) for item, series in history.items()}
    return {"daily": daily, "wape": errors, "wape_week": weekly, "risk": risk, "notes": notes,
            "pattern": {item: demand_pattern(series) for item, series in history.items()}}
