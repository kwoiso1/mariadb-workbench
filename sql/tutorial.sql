-- MariaDB Workbench standalone SQL tutorial
-- Target: MariaDB 11.8+
-- All objects are temporary and scoped to this connection.
-- The script does not read or modify the application's persistent tables.

SELECT VERSION() AS mariadb_version;

-- Make the script safe to rerun in the same SQL session.
DROP TEMPORARY TABLE IF EXISTS demo_principals;
DROP TEMPORARY TABLE IF EXISTS demo_desired_permissions;
DROP TEMPORARY TABLE IF EXISTS demo_effective_permissions;
DROP TEMPORARY TABLE IF EXISTS demo_returning;

SELECT '1. Native UUID and UUID_v4() default' AS tutorial_step;

CREATE TEMPORARY TABLE demo_principals (
    principal_id UUID NOT NULL DEFAULT UUID_v4(),
    username VARCHAR(80) NOT NULL UNIQUE,
    PRIMARY KEY (principal_id)
) ENGINE=InnoDB;

-- The server supplies principal_id; RETURNING displays the inserted row.
INSERT INTO demo_principals (username)
VALUES ('alice')
RETURNING principal_id, username;

SELECT '2. EXCEPT and INTERSECT set operations' AS tutorial_step;

-- Duplicates are deliberate: EXCEPT and INTERSECT use distinct set semantics
-- unless their ALL forms are requested.
CREATE TEMPORARY TABLE demo_desired_permissions (
    permission_code VARCHAR(100) NOT NULL
) ENGINE=InnoDB;

CREATE TEMPORARY TABLE demo_effective_permissions (
    permission_code VARCHAR(100) NOT NULL
) ENGINE=InnoDB;

INSERT INTO demo_desired_permissions (permission_code) VALUES
    ('documents.read'),
    ('documents.read'),
    ('documents.write'),
    ('users.read');

INSERT INTO demo_effective_permissions (permission_code) VALUES
    ('documents.read'),
    ('users.delete'),
    ('users.delete');

SELECT 'Missing permissions (desired EXCEPT effective):' AS result_set;
SELECT permission_code
FROM demo_desired_permissions
EXCEPT
SELECT permission_code
FROM demo_effective_permissions
ORDER BY permission_code;

-- Expected rows: documents.write, users.read

SELECT 'Obsolete permissions (effective EXCEPT desired):' AS result_set;
SELECT permission_code
FROM demo_effective_permissions
EXCEPT
SELECT permission_code
FROM demo_desired_permissions
ORDER BY permission_code;

-- Expected row: users.delete

SELECT 'Unchanged permissions (desired INTERSECT effective):' AS result_set;
SELECT permission_code
FROM demo_desired_permissions
INTERSECT
SELECT permission_code
FROM demo_effective_permissions
ORDER BY permission_code;

-- Expected row: documents.read (only once, despite duplicate input rows)

SELECT '3. INSERT ... RETURNING' AS tutorial_step;

CREATE TEMPORARY TABLE demo_returning (
    id INT NOT NULL AUTO_INCREMENT,
    description VARCHAR(100) NOT NULL,
    PRIMARY KEY (id)
) ENGINE=InnoDB;

INSERT INTO demo_returning (description)
VALUES ('Example record')
RETURNING id, description;

SELECT '4. DELETE ... RETURNING' AS tutorial_step;

DELETE FROM demo_returning
WHERE description = 'Example record'
RETURNING id, description;

SELECT 'The row was deleted; remaining row count should be zero:' AS result_set;
SELECT COUNT(*) AS remaining_rows
FROM demo_returning;

-- Explicit cleanup. Disconnecting also removes any remaining temporary tables.
DROP TEMPORARY TABLE IF EXISTS demo_principals;
DROP TEMPORARY TABLE IF EXISTS demo_desired_permissions;
DROP TEMPORARY TABLE IF EXISTS demo_effective_permissions;
DROP TEMPORARY TABLE IF EXISTS demo_returning;

SELECT 'Tutorial complete; temporary tables have been dropped.' AS status;
