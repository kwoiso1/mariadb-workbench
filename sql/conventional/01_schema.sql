USE workbench_conventional;

CREATE TABLE principals (
    principal_id CHAR(36) NOT NULL,
    username VARCHAR(80) NOT NULL,
    created_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),

    PRIMARY KEY (principal_id),
    UNIQUE KEY uq_principals_username (username)
) ENGINE=InnoDB;


CREATE TABLE desired_permissions (
    principal_id CHAR(36) NOT NULL,
    permission_code VARCHAR(100) NOT NULL,

    PRIMARY KEY (principal_id, permission_code),

    CONSTRAINT fk_desired_principal
        FOREIGN KEY (principal_id)
        REFERENCES principals(principal_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;


CREATE TABLE effective_permissions (
    principal_id CHAR(36) NOT NULL,
    permission_code VARCHAR(100) NOT NULL,
    granted_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),

    PRIMARY KEY (principal_id, permission_code),

    CONSTRAINT fk_effective_principal
        FOREIGN KEY (principal_id)
        REFERENCES principals(principal_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;


CREATE TABLE audit_events (
    event_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    principal_id CHAR(36) NOT NULL,
    action VARCHAR(50) NOT NULL,
    metadata LONGTEXT NOT NULL,
    created_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),

    PRIMARY KEY (event_id),

    KEY ix_audit_principal_created
        (principal_id, created_at),

    CONSTRAINT fk_audit_principal
        FOREIGN KEY (principal_id)
        REFERENCES principals(principal_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;