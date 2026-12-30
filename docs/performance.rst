Performance Optimization
=========================

Tips for optimizing performance when processing large datasets.

Parallel Processing
-------------------

For processing thousands of profiles, enable parallel processing to use multiple CPU cores:

.. code-block:: python

    from mpspline import mpspline

    # Enable parallel processing
    df = mpspline(
        profiles,
        parallel=True,      # Enable multiprocessing
        n_workers=4,        # Use 4 CPU cores (default: all available)
    )

**Performance characteristics:**

- Single process: ~100-500 profiles/second (depends on profile complexity)
- 4 worker processes: ~400-2000 profiles/second (3-4x speedup)
- 8 worker processes: ~800-4000 profiles/second (6-8x speedup)

Results may come back in a different order than the input when ``parallel=True``, so include an identifier such as ``cokey`` in each profile.

The ``batch_size`` parameter is accepted but currently has no effect. To limit memory use, split the input list and call ``mpspline()`` on each part.

Reducing Computation
--------------------

Process only the properties you need:

.. code-block:: python

    # Good: Process only clay
    result = mpspline(profile, var_name=['clay'])

    # Slower: Process all numeric fields
    result = mpspline(profile)

Profile Complexity Impact
-------------------------

Processing time increases with:

1. **Number of horizons** in a profile
2. **Number of properties** being harmonized
3. **Depth interval count**

Example:

.. code-block:: python

    # Fast: 3 horizons, 1 property, standard depths
    result = mpspline(profile, var_name=['clay'])

    # Slower: 20 horizons, 5 properties, 20 custom depths
    result = mpspline(
        profile,
        var_name=['clay', 'sand', 'silt', 'om', 'bdensity'],
        target_depths=[(d, d + 5) for d in range(0, 100, 5)]  # 20 intervals
    )

Memory Usage
------------

Memory usage depends on:

- Dataset size: Number of profiles x number of properties
- Number of workers: More workers = more copies of data

**Example memory usage (single worker):**

- 1,000 profiles x 5 properties: ~5-10 MB
- 100,000 profiles x 5 properties: ~500-1000 MB
- 1,000,000 profiles x 5 properties: ~5-10 GB

**With parallel processing (8 workers):**

Multiply memory usage by number of workers + 20% overhead.

Smoothing Parameter Impact
--------------------------

The ``lam`` parameter does not affect computation time. The spline is found by solving one linear system per profile and property, with no iteration. Choose ``lam`` based on data quality; see :doc:`parameters`.

Benchmarks
----------

Sample run times on a 2022 laptop (Intel i5, 8GB RAM):

**Single profile processing:**

- 1 profile, 1 property: ~5-10 ms
- 1 profile, 5 properties: ~25-50 ms
- 1 profile, 10 properties: ~50-100 ms

**Batch processing (1,000 profiles, 5 properties):**

- Single process: ~2-5 seconds
- 4 workers: ~0.5-1.5 seconds (3-4x speedup)
- 8 workers: ~0.3-0.8 seconds (6-8x speedup)

**Large batch (100,000 profiles, 1 property):**

- Single process: ~30-60 seconds
- 4 workers: ~8-20 seconds
- 8 workers: ~5-10 seconds

Quick Performance Checklist
----------------------------

For best performance with large datasets:

1. Enable parallel processing: ``parallel=True``
2. Process only needed properties: ``var_name=['clay', 'sand']``
3. Use a machine with multiple CPU cores
4. Monitor memory usage with large datasets

Example optimized code:

.. code-block:: python

    from mpspline import mpspline

    # Optimized for performance
    df = mpspline(
        profiles,
        var_name=['clay'],           # Only clay
        parallel=True,               # Use all CPU cores
        n_workers=None,              # Auto-detect CPU count
    )

Profiling
---------

To profile performance of your specific dataset:

.. code-block:: python

    import time
    from mpspline import mpspline

    start = time.time()
    df = mpspline(profiles, parallel=True)
    elapsed = time.time() - start

    profiles_per_second = len(profiles) / elapsed
    print(f"Processed {len(profiles)} profiles in {elapsed:.1f}s")
    print(f"Speed: {profiles_per_second:.0f} profiles/second")
