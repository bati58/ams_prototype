# PDF dependencies

The server imports the unmodified PyFPDF 1.7.2 wheel directly. No pip installation or remote font service is needed. Source and distribution are available from https://pypi.org/project/fpdf/1.7.2/ and https://github.com/reingart/pyfpdf. See fpdf-LGPL-3.0.txt and fpdf-GPL-3.0.txt. Replace the wheel with a compatible version and update the path in documents.py to use a modified library.

Inter Regular and Bold are static instances at weights 400 and 700 generated from assets/inter.woff2 using fontTools. See assets/Inter-LICENSE.txt. The optional Ethiopic font is read from the host and is not distributed here.
