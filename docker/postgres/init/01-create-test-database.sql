-- Runs once, when the Docker database volume is first created.
-- Tests use their own database so they can never damage your development data.
CREATE DATABASE learnara_test OWNER learnara;
