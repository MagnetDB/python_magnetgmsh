"""Arbitrarily nested list flattening."""

import logging

logger = logging.getLogger(__name__)


def flatten(S: list) -> list:
    """Flatten an arbitrarily nested list into a single flat list.

    Parameters
    ----------
    S : list
        Possibly nested list of any depth.

    Returns
    -------
    list
        Flattened elements, in order. A warning is logged (but no
        exception raised) if duplicate elements are found.
    """
    from pandas.core.common import flatten as pd_flatten

    flattened = list(pd_flatten(S))

    # Check for duplicates
    if len(flattened) != len(set(flattened)):
        duplicates = [item for item in set(flattened) if flattened.count(item) > 1]
        logger.warning(f"Duplicates found in flattened list: {duplicates}")

    return flattened
