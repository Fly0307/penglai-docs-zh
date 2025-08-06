.. Penglai-Enclave 中文文档主文件，创建于
   sphinx-quickstart on Thu Jun  24 21:25:43 2025.
   您可以完全按照自己的喜好调整此文件，但至少应包含根 `toctree` 指令。

欢迎来到 Penglai-Enclave 文档!
=====================================

Penglai 是一套基于可信执行环境的安全解决方案。
本网站包含整个项目的概述。

目前支持 RISC-V 平台，包括高性能 MMU RISC-V64 架构和 MCU（RISC-V32，无 MMU）。

系统
----

Penglai 包含一套满足不同场景的系统。

+ Penglai-TVM: 基于 OpenSBI，支持不可信主机和飞地之间的细粒度隔离（页级隔离）。代码维护在 Penglai-TVM_。

+ Penglai-sPMP/PMP: 可以利用 PMP 或我们的 sPMP（S-mode PMP）提案来提供基本的飞地功能。参考 Penglai-sPMP_ 获取更多信息。基于 OpenSBI 的 Nuclei 设备版本维护在 Nuclei-SDK_。

+ Penglai-MCU: 支持 Global Platform 和 PSA。未开源。参考 Penglai-MCU_ 获取更多信息。


.. _Penglai-TVM: https://github.com/Penglai-Enclave/Penglai-Enclave-TVM
.. _Penglai-MCU: https://github.com/Penglai-Enclave/#
.. _Nuclei-SDK: https://github.com/Nuclei-Software/nuclei-linux-sdk/tree/dev_flash_penglai_spmp
.. _Penglai-sPMP: https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP
.. _Penglai-secGear: https://github.com/Penglai-Enclave/Penglai-secGear

.. toctree::
   :maxdepth: 1
   :caption: 快速开始

   Getting-started/intro_zh.rst

.. toctree::
   :maxdepth: 1
   :caption: 教程

   Tutorials/Tutorial-index_zh.rst
   

.. toctree::
   :maxdepth: 1
   :caption: Penglai 手册

   Penglai-manual/Penglai-Opensbi-Extension-API_zh.rst
   Penglai-manual/User-Manual-TVM_zh.rst
   .. Penglai-manual/User-Manual-PMP_zh.rst

.. toctree::
   :maxdepth: 3
   :caption: Penglai-sPMP 完整文档

   Penglai-sPMP/index_zh
   Penglai-sPMP/Penglai-SDK/index_zh.rst

.. toctree::
   :maxdepth: 3
   :caption: Penglai-secGear 完整文档

   Penglai-secGear/index_zh

.. toctree::
   :maxdepth: 1
   :caption: 常见问题

   Getting-started/FAQ_zh
