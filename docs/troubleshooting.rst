Troubleshooting & FAQ
=====================

Common issues and solutions.

Installation Issues
-------------------

**Q: ImportError: No module named 'mpspline'**

A: Make sure mpspline is installed:

.. code-block:: bash

    pip install mpspline

Or verify installation:

.. code-block:: bash

    pip list | grep mpspline

**Q: ModuleNotFoundError when importing**

A: You may have multiple Python environments. Check you're using the right one:

.. code-block:: bash

    which python  # See which Python is active
    python -m pip install mpspline

**Q: Version conflicts with dependencies**

A: Install in a clean virtual environment:

.. code-block:: bash

    python -m venv venv
    source venv/bin/activate
    pip install mpspline

Data Input Issues
-----------------

**Q: ValueError: component_data must contain 'horizons' key**

A: Your input doesn't have a ``'horizons'`` key. In a list with ``strict=False``, such profiles are skipped with a warning instead. The correct structure is:

.. code-block:: python

    # Wrong - no 'horizons' key
    data = {'cokey': 123, 'clay': 25}

    # Correct - has 'horizons' key
    data = {
        'cokey': 123,
        'horizons': [
            {'upper': 0, 'lower': 20, 'clay': 25},
            {'upper': 20, 'lower': 50, 'clay': 30},
        ]
    }

**Q: ValueError: Invalid horizon sequence: ... missing fields: upper, lower**

A: Your horizons don't have recognized depth fields. Use one of these names:

.. code-block:: python

    {'upper': 0, 'lower': 20}      # Recommended
    {'top': 0, 'bottom': 20}
    {'hzdept_r': 0, 'hzdepb_r': 20}  # SSURGO

Other names are not recognized. Rename them first:

.. code-block:: python

    names = {'depth_min': 'upper', 'depth_max': 'lower'}
    horizons = [{names.get(k, k): v for k, v in hz.items()} for hz in horizons]

**Q: ValueError: Invalid horizon sequence**

A: The message lists the cause. Each profile needs at least 2 horizons, and each horizon needs ``lower`` greater than ``upper``:

.. code-block:: python

    # Wrong - inverted
    {'upper': 20, 'lower': 10}

    # Correct - ordered
    {'upper': 10, 'lower': 20}

With ``strict=False`` this is logged as a warning instead of raised, and the profile is not harmonized.

Gaps between horizons are allowed: they are logged as a warning and interpolated. Overlaps, and horizons deeper than 400 cm, raise this error with ``strict=True``. With ``strict=False`` they are logged as a warning, and a property is not harmonized if the horizons that have a value for it overlap: every depth is NaN with the default ``mode='dcm'``, and there is no output with ``'1cm'`` or ``'icm'``:

.. code-block:: python

    # Wrong - overlapping
    {'upper': 0, 'lower': 30}
    {'upper': 20, 'lower': 50}

    # Correct - sequential
    {'upper': 0, 'lower': 20}
    {'upper': 20, 'lower': 50}

**Q: TypeError: list indices must be integers or slices, not str**

A: The default ``output_type='long'`` returns a list of records for a single profile. Use wide output to look up values by name:

.. code-block:: python

    result = mpspline(profile, output_type='wide')
    print(result['clay_0_5'])

Output Issues
-------------

**Q: Output contains NaN values**

A: This usually happens when the profile doesn't extend to those depths:

.. code-block:: python

    # Profile only goes to 80cm
    profile = {
        'horizons': [
            {'upper': 0, 'lower': 20, 'clay': 20},
            {'upper': 20, 'lower': 80, 'clay': 30},  # Stops at 80cm
        ]
    }

    result = mpspline(profile)
    # 100-200cm is NaN because the profile doesn't go that deep.
    # 60-100cm is the average of the 60-80cm part that is covered.

With ``strict=False``, a property also gives NaN for every depth if the horizons that have a value for it overlap. See the question on invalid horizon sequences above.

Solution: Either extend your profile or use custom depths:

.. code-block:: python

    # Option 1: Only use depths your profile covers
    result = mpspline(
        profile,
        target_depths=[(0, 5), (5, 15), (15, 30), (30, 60), (60, 80)]
    )

    # Option 2: Extend profile with lower horizon
    profile['horizons'].append({
        'upper': 80,
        'lower': 120,
        'clay': 28,
    })

**Q: Predicted values seem unrealistic**

A: You may need to add value constraints:

.. code-block:: python

    # Without constraints, clay might go above 100%
    result = mpspline(profile)

    # With constraints
    result = mpspline(
        profile,
        var_name=['clay'],
        vlow=0.0,
        vhigh=100.0
    )

**Q: Some properties missing from output**

A: Non-numeric properties are skipped. Check that your properties are numbers:

.. code-block:: python

    horizon = {
        'upper': 0,
        'lower': 20,
        'clay': 25.0,           # Numeric - included
        'sand': '40.0',         # Numeric string - converted and included
        'texture': 'loam',      # Other string - skipped
    }

Also check that any names passed in ``var_name`` match the horizon keys exactly. Names that are not found are ignored.

Processing Issues
-----------------

**Q: Processing is very slow**

A: Enable parallel processing and limit the properties:

.. code-block:: python

    # Enable parallel processing
    df = mpspline(
        profiles,
        parallel=True,      # Use multiple cores
        var_name=['clay'],  # Process only needed properties
    )

**Q: Memory error with large dataset**

A: Split the input and process it in parts.

.. code-block:: python

    for i in range(0, len(profiles), 10000):
        df = mpspline(profiles[i:i + 10000])
        df.to_csv(f'part_{i}.csv', index=False)

**Q: Parallel processing doesn't work on Windows**

A: Wrap your code in ``if __name__ == '__main__':``

.. code-block:: python

    from mpspline import mpspline

    if __name__ == '__main__':
        df = mpspline(profiles, parallel=True)

**Q: Getting errors like "RuntimeError: An attempt has been made..."**

A: This usually means the above issue on Windows. Use the ``if __name__ == '__main__':`` pattern.

Validation Errors
-----------------

**Q: What does "strict mode" mean?**

A:

.. code-block:: python

    # Lenient mode (default, strict=False)
    # Logs warnings, skips bad profiles, returns results for valid ones
    df = mpspline(profiles, strict=False)

    # Strict mode (strict=True)
    # Raises exception on first error
    df = mpspline(profiles, strict=True)

Use ``strict=True`` when debugging, ``strict=False`` for production.

**Q: How do I see validation warnings?**

A: Configure Python logging:

.. code-block:: python

    import logging
    logging.basicConfig(level=logging.WARNING)

    result = mpspline(profile, strict=False)

Advanced Issues
---------------

**Q: Why is the row order different between runs?**

A: With ``parallel=True``, profiles are returned as workers finish. The values are the same. Sort by your identifier column if order matters.

**Q: How do I compare results with the R mpspline2?**

A: Use the same ``lam``, ``vlow``, ``vhigh`` and depths. The two packages solve the same equations, so interval estimates and RMSE should agree to floating-point precision when horizon depths are whole centimeters. Known differences:

- When the profile bottom is a fractional depth, the interval containing it can differ or be missing in one package, and ``mpspline2`` can return a value for an interval below the profile where mpspline returns NaN
- If the first horizon has no bottom depth, the last has no top depth, or any other horizon is missing a depth, mpspline drops that horizon, while ``mpspline2`` gives missing values or an error
- If a profile has only one usable horizon for a property, ``mpspline2`` can return the measured value within that horizon, while mpspline returns missing values
- The 1cm output of ``mpspline2`` ends at the deepest output depth, while the output of mpspline ends just below the profile

**Q: What's the meaning of the 'lam' parameter?**

A: It's the smoothing parameter in the spline algorithm. Larger values give a smoother curve; smaller values follow the data more closely. This matches the R package ``mpspline2``. See :doc:`parameters` for details.

Still Having Issues?
--------------------

If you've tried the above solutions:

1. Check the full documentation: https://py-mpspline.readthedocs.io
2. Review the examples in the ``examples/`` directory
3. Look at the docstrings: ``help(mpspline.mpspline)``
4. Open an issue on GitHub: https://github.com/brownag/py-mpspline/issues

When reporting an issue, please include:

- Python version: ``python --version``
- mpspline version: ``python -c "import mpspline; print(mpspline.__version__)"``
- Minimal code that reproduces the issue
- Full error message and traceback
