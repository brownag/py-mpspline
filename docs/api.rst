API Reference
=============

Complete API documentation for mpspline.

Main Function
-------------

.. autofunction:: mpspline.spline.mpspline

Classes
-------

HorizonSequence
~~~~~~~~~~~~~~~

.. autoclass:: mpspline.spline.HorizonSequence
   :members:
   :undoc-members:

ValidationResult
~~~~~~~~~~~~~~~~

.. autoclass:: mpspline.validation.ValidationResult
   :members:

Secondary Functions
-------------------

Single Profile Processing
~~~~~~~~~~~~~~~~~~~~~~~~~~

.. autofunction:: mpspline.spline.mpspline_one

Conversion
~~~~~~~~~~

.. autofunction:: mpspline.spline.to_soilprofilecollection

Algorithm Functions
~~~~~~~~~~~~~~~~~~~

.. autofunction:: mpspline.algorithm.spline_one

.. autofunction:: mpspline.algorithm.spline_multiple

Validation
~~~~~~~~~~

.. autofunction:: mpspline.validation.validate_horizon_sequence

Constants
---------

Standard Depths
~~~~~~~~~~~~~~~

.. autodata:: mpspline.constants.GLOBALSM_DEPTHS

Standard Soil Properties
~~~~~~~~~~~~~~~~~~~~~~~~

.. autodata:: mpspline.constants.STANDARD_SOIL_PROPERTIES

Spline Tolerance
~~~~~~~~~~~~~~~~

.. autodata:: mpspline.constants.SPLINE_TOLERANCE
