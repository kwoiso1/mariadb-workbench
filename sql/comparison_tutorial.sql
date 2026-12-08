-- MariaDB Workbench: conventional versus MariaDB-native SQL tutorial
-- Target: MariaDB 11.8.9+
-- All tables are temporary and scoped to this connection.
-- The examples do not modify the application's persistent tables.

SELECT VERSION() AS mariadb_version;

DROP TEMPORARY TABLE IF EXISTS conventional_principals;
DROP TEMPORARY TABLE IF EXISTS native_principals;
DROP TEMPORARY TABLE IF EXISTS desired_permissions_demo;
DROP TEMPORARY TABLE IF EXISTS effective_permissions_demo;
DROP TEMPORARY TABLE IF EXISTS conventional_returning_demo;
DROP TEMPORARY TABLE IF EXISTS native_returning_demo;

-- ---------------------------------------------------------------------
-- 1. UUID storage and generation
-- ---------------------------------------------------------------------
SELECT '1A. Conventional: CHAR(36), identifier supplied by the application' AS tutorial_step;

CREATE TEMPORARY TABLE conventional_principals (
    principal_id CHAR(36) NOT NULL,
    username VARCHAR(80) NOT NULL UNIQUE,
    PRIMARY KEY (principal_id)
) ENGINE=InnoDB;

-- In the application, Python creates this value with uuid.uuid4().
SET @application_generated_uuid = '123e4567-e89b-42d3-a456-426614174000';
INSERT INTO conventional_principals (principal_id, username)
VALUES (@application_generated_uuid, 'conventional-alice');

SELECT principal_id, username
FROM conventional_principals
WHERE username = 'conventional-alice';

SELECT '1B. MariaDB-native: UUID, UUID_v4() default, no identifier parameter' AS tutorial_step;

CREATE TEMPORARY TABLE native_principals (
    principal_id UUID NOT NULL DEFAULT UUID_v4(),
    username VARCHAR(80) NOT NULL UNIQUE,
    PRIMARY KEY (principal_id)
) ENGINE=InnoDB;

INSERT INTO native_principals (username)
VALUES ('native-alice')
RETURNING principal_id, username;

-- UUIDv7 is available from MariaDB 11.7. It is time-ordered, unlike v4.
SELECT UUID_v4() AS random_uuid_v4, UUID_v7() AS time_ordered_uuid_v7;

-- ---------------------------------------------------------------------
-- 2. Permission comparison
-- ---------------------------------------------------------------------
SELECT '2A. Conventional application approach: fetch both sets, compare in Python' AS tutorial_step;

CREATE TEMPORARY TABLE desired_permissions_demo (
    permission_code VARCHAR(100) NOT NULL
) ENGINE=InnoDB;
CREATE TEMPORARY TABLE effective_permissions_demo (
    permission_code VARCHAR(100) NOT NULL
) ENGINE=InnoDB;

INSERT INTO desired_permissions_demo VALUES
    ('documents.read'), ('documents.read'),
    ('documents.write'), ('users.read');
INSERT INTO effective_permissions_demo VALUES
    ('documents.read'), ('users.delete'), ('users.delete');

-- The conventional application issues these two SELECTs, fetches both
-- result sets, then performs set difference/intersection in Python:
-- missing = desired - effective
-- obsolete = effective - desired
-- unchanged = desired & effective
SELECT permission_code
FROM desired_permissions_demo
ORDER BY permission_code;
SELECT permission_code
FROM effective_permissions_demo
ORDER BY permission_code;

-- A portable SQL equivalent uses EXISTS/NOT EXISTS (shown for reference).
SELECT DISTINCT d.permission_code AS missing_permission
FROM desired_permissions_demo AS d
WHERE NOT EXISTS (
    SELECT 1
    FROM effective_permissions_demo AS e
    WHERE e.permission_code = d.permission_code
)
ORDER BY missing_permission;

SELECT DISTINCT e.permission_code AS obsolete_permission
FROM effective_permissions_demo AS e
WHERE NOT EXISTS (
    SELECT 1
    FROM desired_permissions_demo AS d
    WHERE d.permission_code = e.permission_code
)
ORDER BY obsolete_permission;

SELECT DISTINCT d.permission_code AS unchanged_permission
FROM desired_permissions_demo AS d
WHERE EXISTS (
    SELECT 1
    FROM effective_permissions_demo AS e
    WHERE e.permission_code = d.permission_code
)
ORDER BY unchanged_permission;

SELECT '2B. MariaDB-native: EXCEPT and INTERSECT return set differences in SQL' AS tutorial_step;

SELECT permission_code AS missing_permission
FROM desired_permissions_demo
EXCEPT
SELECT permission_code
FROM effective_permissions_demo
ORDER BY missing_permission;

SELECT permission_code AS obsolete_permission
FROM effective_permissions_demo
EXCEPT
SELECT permission_code
FROM desired_permissions_demo
ORDER BY obsolete_permission;

SELECT permission_code AS unchanged_permission
FROM desired_permissions_demo
INTERSECT
SELECT permission_code
FROM effective_permissions_demo
ORDER BY unchanged_permission;

-- Both approaches produce the same logical sets:
-- missing: documents.write, users.read
-- obsolete: users.delete
-- unchanged: documents.read
-- Duplicate input rows do not duplicate results because these are sets.

-- ---------------------------------------------------------------------
-- 3. INSERT ... RETURNING
-- ---------------------------------------------------------------------
SELECT '3A. Conventional: INSERT, then SELECT the inserted rows' AS tutorial_step;

CREATE TEMPORARY TABLE conventional_returning_demo (
    principal_id CHAR(36) NOT NULL,
    permission_code VARCHAR(100) NOT NULL,
    granted_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (principal_id, permission_code)
) ENGINE=InnoDB;

INSERT INTO conventional_returning_demo (principal_id, permission_code)
VALUES (@application_generated_uuid, 'reports.read');

SELECT permission_code, granted_at
FROM conventional_returning_demo
WHERE principal_id = @application_generated_uuid
  AND permission_code = 'reports.read';

SELECT '3B. MariaDB-native: INSERT ... RETURNING returns affected rows directly' AS tutorial_step;

CREATE TEMPORARY TABLE native_returning_demo (
    principal_id UUID NOT NULL,
    permission_code VARCHAR(100) NOT NULL,
    granted_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (principal_id, permission_code)
) ENGINE=InnoDB;

SELECT principal_id INTO @native_principal_id
FROM native_principals
WHERE username = 'native-alice';

INSERT INTO native_returning_demo (principal_id, permission_code)
VALUES (@native_principal_id, 'reports.read')
RETURNING permission_code, granted_at;

-- ---------------------------------------------------------------------
-- 4. DELETE ... RETURNING
-- ---------------------------------------------------------------------
SELECT '4A. Conventional: SELECT the rows, then DELETE them' AS tutorial_step;

SELECT permission_code, granted_at
FROM conventional_returning_demo
WHERE principal_id = @application_generated_uuid
  AND permission_code = 'reports.read';

DELETE FROM conventional_returning_demo
WHERE principal_id = @application_generated_uuid
  AND permission_code = 'reports.read';

SELECT '4B. MariaDB-native: DELETE ... RETURNING returns the deleted rows' AS tutorial_step;

DELETE FROM native_returning_demo
WHERE principal_id = @native_principal_id
  AND permission_code = 'reports.read'
RETURNING permission_code, granted_at;

SELECT '5. Cleanup' AS tutorial_step;
DROP TEMPORARY TABLE IF EXISTS conventional_principals;
DROP TEMPORARY TABLE IF EXISTS native_principals;
DROP TEMPORARY TABLE IF EXISTS desired_permissions_demo;
DROP TEMPORARY TABLE IF EXISTS effective_permissions_demo;
DROP TEMPORARY TABLE IF EXISTS conventional_returning_demo;
DROP TEMPORARY TABLE IF EXISTS native_returning_demo;
SELECT 'Comparison tutorial complete; all temporary tables were dropped.' AS status;
