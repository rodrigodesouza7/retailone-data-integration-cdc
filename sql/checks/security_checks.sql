-- Read-only catalog audit; never select password verifiers.
SELECT rolname, rolcanlogin, rolsuper, rolcreatedb, rolcreaterole,
       rolreplication, rolbypassrls, rolinherit
FROM pg_roles WHERE rolname !~ '^pg_' ORDER BY rolname;
SELECT nspname, pg_get_userbyid(nspowner) AS owner, nspacl
FROM pg_namespace WHERE nspname IN ('public','retail','bronze','silver','gold') ORDER BY nspname;
SELECT datname, datacl FROM pg_database WHERE datname IN (current_database(),'postgres');
SELECT pg_get_userbyid(defaclrole), defaclnamespace, defaclobjtype, defaclacl FROM pg_default_acl;
SELECT pg_get_userbyid(roleid) AS granted_role, pg_get_userbyid(member) AS member
FROM pg_auth_members WHERE pg_get_userbyid(member) !~ '^pg_';
