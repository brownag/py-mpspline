Algorithm Overview
===================

This page explains the algorithm behind mpspline.

Background
----------

mpspline implements the mass-preserving equal-area quadratic smoothing spline algorithm described in:

Bishop, T.F.A., McBratney, A.B., & Laslett, G.M. (1999). *Modelling soil attribute depth functions with equal-area quadratic smoothing splines.* Geoderma, 89(3-4), 185-208.

What It Does
~~~~~~~~~~~~

Given soil horizon data at varying depths, the algorithm:

1. Fits a smooth function through the data
2. Generates 1cm predictions across the profile depth
3. Averages predictions to standardized depth intervals
4. **Preserves mass**: The spline's average over each original horizon equals that horizon's fitted value, which approaches the measured value as ``lam`` approaches 0

Why It Matters
~~~~~~~~~~~~~~

Soil data is usually collected at irregular depths (horizons):

.. code-block:: text

    Depth (cm)    Clay (%)
    0-20          24.5      (Ap horizon)
    20-50         35.2      (Bt horizon)
    50-80         32.0      (BC horizon)

But analysis often requires standardized depths. With the default ``lam=0.1``, this profile gives:

.. code-block:: text

    Depth (cm)    Clay (%)
    0-5           22.5
    5-15          24.1
    15-30         30.6
    30-60         35.4
    60-100        31.3      (average of 60-80 cm, where the profile ends)

Values within a horizon vary with depth, but their average over that horizon stays close to the measured value. How close depends on ``lam``.

How It Works
~~~~~~~~~~~~

The algorithm has three main steps:

**Step 1: Estimate Spline Parameters**

- Fit a continuous function using quadratic spline pieces
- Each piece defined by parameters at control points
- Smoothing parameter (lambda) controls how far fitted values may depart from the measurements

**Step 2: Generate Predictions**

- Use the fitted spline to predict values at 1cm intervals
- Creates a continuous depth function from discrete horizons

**Step 3: Aggregate to Standard Depths**

- Average predictions within each target depth interval
- Output harmonized values at standardized depths

Implementation Details
----------------------

The fitted horizon averages :math:`\bar{\mathbf{s}}` are found from the measured values :math:`\mathbf{y}` by solving:

.. math::

    \left(\mathbf{I} + 6 n \lambda \mathbf{Q}^T \mathbf{R}^{-1} \mathbf{Q}\right) \bar{\mathbf{s}} = \mathbf{y}

Where :math:`n` is the number of horizons and :math:`\mathbf{Q}` takes differences between adjacent horizons. This is the same system solved by ``mpspline2``. The matrix :math:`\mathbf{R}` has diagonal elements:

.. math::

    R_{ii} = 2(h_i + h_{i+1}) + 6g_i

Where :math:`h_i` is the thickness of layer :math:`i` and :math:`g_i` is the gap between layers.

Key Properties
--------------

**Mass Preservation**

For each original horizon :math:`i`, the average of the spline :math:`f` equals the fitted value :math:`\bar{s}_i`:

.. math::

    \frac{1}{d_{bottom} - d_{top}} \int_{d_{top}}^{d_{bottom}} f(x)\,dx = \bar{s}_i

With ``lam=0``, :math:`\bar{s}_i` is exactly the measured value. With ``lam > 0`` it moves away from the measured value, and the difference grows with ``lam``. The ``rmse`` returned by ``spline_one()`` summarizes that difference. Use ``mode='icm'`` to see the fitted values themselves.

Two details can shift averages slightly: the 1cm predictions are evaluated at the top of each centimeter, and clipping to ``vlow``/``vhigh`` changes any value outside those limits.

**Continuity**

The function is:

- Continuous: No jumps
- Smooth: No sharp angles
- Differentiable: Can compute slopes

Parameters That Matter
----------------------

.. _lambda:

**lambda (lam)**

Smoothing parameter (default: 0.1). It is the weight on the roughness penalty, so **larger values give a smoother curve** and smaller values follow the data more closely:

- **Small lambda** (0.01): Little smoothing. Fitted horizon averages nearly equal the measured values.
- **Default lambda** (0.1): Light smoothing.
- **Large lambda** (1.0 and above): Strong smoothing. Differences between horizons shrink, and for very large values every depth approaches the mean of the horizon values.

The meaning and scale are the same as ``lam`` in the R package ``mpspline2``.

For the three-horizon profile above, the fitted horizon averages are:

.. code-block:: text

    Horizon   Measured   lam=0.01   lam=0.1   lam=1.0   lam=10
    0-20      24.50      24.52      24.71     25.96     28.73
    20-50     35.20      35.17      34.89     33.26     31.09
    50-80     32.00      32.01      32.09     32.48     31.88

Example:

.. code-block:: python

    # Follow the data closely
    result = mpspline(profile, lam=0.01)

    # Default
    result = mpspline(profile, lam=0.1)

    # Smoother curve for noisy data
    result = mpspline(profile, lam=1.0)

**vlow and vhigh**

Value constraints (default: 0.0 and 1000.0)

Ensures predictions stay within realistic ranges:

.. code-block:: python

    # Clay: 0-100%
    result = mpspline(profile, var_name=['clay'], vlow=0, vhigh=100)

    # Bulk density: 1-2 g/cm3
    result = mpspline(
        profile,
        var_name=['bdensity'],
        vlow=1.0,
        vhigh=2.0
    )

Strengths
---------

1. **Mass preservation**: Horizon averages are kept, up to the smoothing set by ``lam``
2. **Smooth predictions**: No artificial discontinuities
3. **Flexibility**: Works with any horizon configuration
4. **Robustness**: Handles variable number of horizons
5. **Speed**: Efficient computation

Limitations
-----------

1. **Extrapolation**: Cannot extend beyond profile depth
2. **Few horizons**: Requires minimum 2 horizons per profile
3. **Assumption**: Assumes smooth depth function (not appropriate for all properties)
4. **Parameter selection**: Choice of lambda affects results

When to Use Different Lambda Values
------------------------------------

**Use lambda = 0.01 (follow the data):**

- Measurements are accurate and precise
- Fitted horizon averages should stay close to observed values

**Use lambda = 0.1 (default):**

- Normal soil profile data
- When in doubt, use this

**Use lambda = 1.0 (smooth):**

- Noisy or uncertain measurements
- Variability between horizons seems excessive
- Real contrasts between horizons may be reduced

Algorithm Diagram
-----------------

Simplified flow:

.. code-block:: text

    Input Horizons
         |
    Estimate Spline Parameters (using lambda)
         |
    Generate Predictions at 1cm intervals
         |
    Apply Constraints (vlow, vhigh)
         |
    Aggregate to Standard Depths
         |
    Output Harmonized Values

Example Walkthrough
-------------------

Given this profile:

.. code-block:: text

    Horizon  | Depth    | Clay
    ---------|----------|------
    Ap       | 0-20cm   | 24.5%
    Bt       | 20-50cm  | 35.2%

**Step 1**: Fit spline function

The algorithm finds one quadratic per horizon such that:

- The average over 0-20 cm is 24.6 (measured: 24.5)
- The average over 20-50 cm is 35.1 (measured: 35.2)
- The curve and its slope are continuous at 20 cm

The small differences from the measured values come from the default ``lam=0.1``.

**Step 2**: Generate 1cm predictions

Spline function evaluated at every 1cm:

.. code-block:: text

    Depth   | Prediction
    --------|-----------
    0 cm    | 22.5%
    1 cm    | 22.6%
    ...
    20 cm   | 28.8%
    ...
    49 cm   | 38.2%

**Step 3**: Aggregate to standard depths

Average predictions within intervals:

.. code-block:: text

    Interval    | Average of Predictions
    ------------|-----------------------
    0-5cm       | 22.6%
    5-15cm      | 24.1%
    15-30cm     | 29.9%
    30-60cm     | 36.7% (average of 30-50 cm, where the profile ends)
    60-100cm    | NaN (below the profile)
    100-200cm   | NaN (below the profile)

Further Reading
---------------

- Bishop et al. (1999): Original algorithm paper, https://doi.org/10.1016/S0016-7061(99)00003-8
- Malone et al. (2009): Application to soil carbon mapping, https://doi.org/10.1016/j.geoderma.2009.10.007
- mpspline2 R package: Reference implementation, https://github.com/obrl-soil/mpspline2
