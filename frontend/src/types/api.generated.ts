// GENERATED from docs/api-spec.yml by scripts/api-types.mjs. Do not edit by hand.
// Regenerate with `npm run generate:api`.

export interface paths {
    "/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Liveness and database connectivity check */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Service is healthy */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": {
                            /** @example ok */
                            status?: string;
                        };
                    };
                };
                /** @description Database is unreachable (code `SERVICE_UNAVAILABLE`; no connection details are exposed) */
                503: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
            };
        };
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/auth/register": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Register a new student account
         * @description Public registration always creates role `student`. Teacher and administrator accounts are created out of band (CLI commands, see development guide) to prevent privilege escalation.
         */
        post: {
            parameters: {
                query?: never;
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody: {
                content: {
                    "application/json": components["schemas"]["RegisterRequest"];
                };
            };
            responses: {
                /** @description User created */
                201: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["User"];
                    };
                };
                409: components["responses"]["Conflict"];
                422: components["responses"]["ValidationError"];
                /** @description Too many registrations from this client address (code `RATE_LIMITED`). Configurable (`REGISTER_RATE_LIMIT`, default 5/minute); counters are in memory per process. */
                429: {
                    headers: {
                        /** @description Seconds until another attempt is allowed */
                        "Retry-After"?: number;
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/auth/login": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Obtain an access token (teacher, student) or a challenge (administrator)
         * @description A teacher or a student receives the access token. An administrator never receives one from
         *     this operation (change `admin-security`): once the password is verified it receives a
         *     challenge, valid for `MFA_CHALLENGE_EXPIRE_SECONDS`, to send with a one-time code to
         *     `POST /auth/mfa/verify`. An administrator without an enrolled factor, or when the server has
         *     no `MFA_MASTER_KEY`, gets the same 401 as a wrong password.
         */
        post: {
            parameters: {
                query?: never;
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody: {
                content: {
                    "application/json": {
                        /**
                         * Format: email
                         * @description ASCII only; compared in lowercase
                         */
                        email: string;
                        /** Format: password */
                        password: string;
                    };
                };
            };
            responses: {
                /** @description Authenticated (token), or password verified for an administrator (challenge) */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["TokenResponse"] | components["schemas"]["MfaChallengeResponse"];
                    };
                };
                /** @description Unknown email, wrong password, a disabled account or an administrator that cannot complete the second factor (identical response for all; code `INVALID_CREDENTIALS`) */
                401: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                422: components["responses"]["ValidationError"];
                /** @description Too many login attempts from this client address (code `RATE_LIMITED`). Limit is configurable (`LOGIN_RATE_LIMIT`, default 10/minute); counters are in memory per process. */
                429: {
                    headers: {
                        /** @description Seconds until another attempt is allowed */
                        "Retry-After"?: number;
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                /** @description Database unreachable (code `SERVICE_UNAVAILABLE`; no connection details) */
                503: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
            };
        };
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/auth/mfa/verify": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Second step of an administrator's sign-in
         * @description Exchanges the challenge of `POST /auth/login` and the current six-digit code of the
         *     authenticator for the access token (change `admin-security`). The token has the lifetime
         *     `ADMIN_JWT_EXPIRE_MINUTES` (default 15) and carries `amr` with `otp`; an administrator token
         *     without it is refused everywhere. Every failure is the same 401 as a failed login: wrong,
         *     reused or malformed code, expired or invalid challenge (an access token is not one), account
         *     disabled, revoked, not enrolled or locked. Failed codes are counted per account in the
         *     database; after `MFA_MAX_FAILURES` consecutive failures the account is refused for
         *     `MFA_LOCK_MINUTES`, even with a correct code. A code is accepted once. No operation of this
         *     API creates, shows, changes or removes a factor: that is done by the operator commands.
         */
        post: {
            parameters: {
                query?: never;
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody: {
                content: {
                    "application/json": {
                        challenge: string;
                        /** @description Six digits; anything else is the generic 401 */
                        code: string;
                    };
                };
            };
            responses: {
                /** @description Both factors verified */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["TokenResponse"];
                    };
                };
                /** @description Refused (identical response for every reason; code `INVALID_CREDENTIALS`) */
                401: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                422: components["responses"]["ValidationError"];
                /** @description Too many attempts from this client address (code `RATE_LIMITED`); shares the limit of login */
                429: {
                    headers: {
                        /** @description Seconds until another attempt is allowed */
                        "Retry-After"?: number;
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/auth/logout": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Revoke every token of the caller (sign out)
         * @description Acts only on the account of the token, whatever its role (change `admin-security`). The
         *     account's token version moves up by one and is committed before the answer, so this token
         *     and every other one issued to the account before is answered 401 on its next use, in every
         *     process. A token that is missing, expired, malformed or already revoked is 401 and changes
         *     nothing. A disabled account is answered 401 as well. Signing in again issues tokens of the
         *     new version. There is no body and no per-token revocation.
         */
        post: {
            parameters: {
                query?: never;
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Every token of the account is revoked */
                204: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content?: never;
                };
                401: components["responses"]["Unauthorized"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/users/me": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Current user profile */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Current user */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["User"];
                    };
                };
                401: components["responses"]["Unauthorized"];
            };
        };
        put?: never;
        post?: never;
        /**
         * Delete the account and all associated personal data (right to erasure)
         * @description Acts only on the account of the token; no identifier is read from the request. The caller
         *     confirms with the current password in the JSON body (a body on `DELETE` is unusual: clients
         *     and proxies that drop it cannot use this operation). In one transaction the account, its
         *     enrolments and its conversations with their messages and sources are removed, whatever the
         *     state of the consent. Subjects, documents and topics remain. A teacher who owns a subject
         *     gets 409. Every request with a well-formed body counts toward a limit per account
         *     (`ACCOUNT_DELETE_RATE_LIMIT`, default 5/minute; in memory, per process). A wrong password is
         *     403 and not 401, because the interface ends the session on a 401. A token of a deleted
         *     account is answered 401. Deleting does not rewrite backups, and a restore brings the
         *     account back (see the operations guide). A 503 means the outcome is uncertain.
         */
        delete: {
            parameters: {
                query?: never;
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody: {
                content: {
                    "application/json": {
                        password: string;
                    };
                };
            };
            responses: {
                /** @description Account and data deleted */
                204: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content?: never;
                };
                401: components["responses"]["Unauthorized"];
                /** @description The password is not the caller's (code `PASSWORD_CONFIRMATION_FAILED`); nothing is deleted */
                403: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                /** @description A teacher who owns subjects cannot delete the account; nothing changes */
                409: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                422: components["responses"]["ValidationError"];
                /** @description Too many attempts for this account (code `RATE_LIMITED`); nothing is deleted */
                429: {
                    headers: {
                        /** @description Seconds until another attempt is allowed */
                        "Retry-After"?: number;
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/users/me/consent": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Record acceptance of the privacy policy */
        post: {
            parameters: {
                query?: never;
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody: {
                content: {
                    "application/json": {
                        /** @example 2026-12-v3 */
                        consent_version: string;
                    };
                };
            };
            responses: {
                /** @description Consent recorded (version and date updated, also on re-acceptance) */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["User"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                /**
                 * @description Validation failed. A version that is not the currently configured policy version returns code
                 *     `INVALID_CONSENT_VERSION` with `details.current_version`; an empty or over-long value returns `VALIDATION_ERROR`.
                 */
                422: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        /**
         * Withdraw the consent to the privacy policy
         * @description Acts only on the account of the token. The accepted version is moved aside (kept as stored
         *     evidence, not returned), `consent_version` becomes null, `consent_withdrawn_at` is set and
         *     `consent_accepted_at` is kept. Nothing is deleted. From then on the chat answers 403
         *     `CONSENT_REQUIRED`; a turn in flight is not stored. Without an accepted version nothing
         *     changes and the answer is still 200. What was already sent to the model provider is not
         *     recalled. Accepting again uses `POST /users/me/consent`.
         */
        delete: {
            parameters: {
                query?: never;
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description The updated profile */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["User"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/users/me/conversations": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /**
         * Delete all of the current student's conversations (right to erasure)
         * @description Role student. Permanent and irreversible.
         */
        delete: {
            parameters: {
                query?: never;
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description All conversations deleted */
                204: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content?: never;
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/users/me/preferences": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /**
         * Delete the current student's explanation preferences of every subject (right to erasure)
         * @description Role student. Removes the choices of every subject, also of a subject the student is no longer enrolled
         *     in, and nobody else's. Answers 204 also when there is nothing to delete. It needs no consent and keeps
         *     working while `STUDENT_PREFERENCES_ENABLED` is `false`, so a student can always remove what was stored.
         *     Permanent and irreversible; backups are not touched (`docs/technical-debt.md`, TD-085).
         */
        delete: {
            parameters: {
                query?: never;
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Every explanation preference of the caller deleted */
                204: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content?: never;
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List subjects visible to the caller (teacher - taught subjects; student - enrolled subjects; role admin gets 403) */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Subjects */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Subject"][];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
            };
        };
        put?: never;
        /** Create a subject (role teacher) */
        post: {
            parameters: {
                query?: never;
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody: {
                content: {
                    "application/json": components["schemas"]["SubjectCreate"];
                };
            };
            responses: {
                /** @description Subject created */
                201: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Subject"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                409: components["responses"]["Conflict"];
                422: components["responses"]["ValidationError"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
            };
            cookie?: never;
        };
        /** Get a subject (owner teacher or enrolled student; another teacher or student gets 404; role admin gets 403) */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Subject */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Subject"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                422: components["responses"]["ValidationError"];
            };
        };
        put?: never;
        post?: never;
        /** Delete a subject with its documents, chunks, enrollments and conversations (role teacher, owner; another teacher gets 404) */
        delete: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Subject deleted */
                204: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content?: never;
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                422: components["responses"]["ValidationError"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/enrollments": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
            };
            cookie?: never;
        };
        /** List enrolled students, ordered by creation time (role teacher, owner) */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Enrollments */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Enrollment"][];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                422: components["responses"]["ValidationError"];
            };
        };
        put?: never;
        /**
         * Enroll a registered student by email (role teacher, owner)
         * @description An email that belongs to no account, or to a teacher, answers the same 404 (no pre-enrollment).
         *     Enrolling a student twice answers 409.
         */
        post: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                };
                cookie?: never;
            };
            requestBody: {
                content: {
                    "application/json": {
                        /**
                         * Format: email
                         * @description ASCII only (non-ASCII is rejected with 422); stored and matched in lowercase
                         */
                        student_email: string;
                    };
                };
            };
            responses: {
                /** @description Student enrolled */
                201: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Enrollment"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                409: components["responses"]["Conflict"];
                422: components["responses"]["ValidationError"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/enrollments/{student_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /** Remove a student from a subject (role teacher, owner) */
        delete: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                    student_id: string;
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Enrollment removed */
                204: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content?: never;
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                422: components["responses"]["ValidationError"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/activity": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
            };
            cookie?: never;
        };
        /**
         * Aggregate activity of a subject for its owning teacher (disabled by default)
         * @description Aggregate figures only: numbers, dates and the file names of the documents of the subject. Never
         *     the text of a question or an answer, and never an identifier, name, e-mail or figure of a student.
         *     Only the teacher who owns the subject reads it; another teacher's subject and an unknown subject
         *     answer the same 404, and a student or an anonymous caller is refused (403, 401) before the
         *     capability is looked at.
         *
         *     The capability is switched off by the setting `TEACHER_ACTIVITY_ENABLED` (default `false`): while it
         *     is off a teacher gets 404. It stays off until the privacy text, the legal review and the consent
         *     version are in place. **The read does not look at what a student accepted**: it counts
         *     earlier activity written under earlier policies (TD-072), which the legal evaluation of the
         *     real data has to settle before it is switched on.
         *
         *     Rules: a figure that comes from fewer than `minimum_group` (5) distinct students is `null`,
         *     including a figure with no student at all; a subject with fewer than `minimum_group` active
         *     students shows only `enrolled_students`. The window is aligned to whole weeks (Monday to Sunday,
         *     UTC) and covers at most 12 weeks (84 days); `start` and `end` are widened to those weeks and the
         *     response states the window actually computed. **Only weeks that have ended are shown**: the open
         *     week is never part of the window, an `end` inside it (or in the future) is cut at the last Sunday
         *     that has passed (a week counts as ended one hour after its Sunday); apart from the enrolled count, enrolments, unenrolments, deletions of conversations and changes to the documents of the subject, a read gives the same answer at any moment of one week. **The weeks that start
         *     before the last unenrolment of the subject are not shown** (the subject keeps the moment of its
         *     last unenrolment, which no response carries), so the window can be shorter than requested and can
         *     hold no week at all: then `weeks` is 0, `start` is the day after `end`, `questions` is empty and
         *     every window-wide figure is `null`, while `enrolled_students` is still given. Only students
         *     currently enrolled count, and only the data that exists when the request is made (deleting a
         *     conversation, or unenrolling a student, lowers the next result); no figure is stored. `no_material_rate` is the share of answers that stored
         *     no source; `no_cited_source_rate` the share of answers that do not cite any of their sources (it
         *     includes the answers with no material) and is never a measure of quality. `cited_appearances` is
         *     the number of answers that cite the document: it is not semantic support and not proof that the
         *     material was used. Both rates are `null` below the minimum group. `active_students`, the two
         *     rates and `cited_appearances` cover the whole window that is returned; `enrolled_students` is
         *     the number enrolled when the request is made. `documents` lists current documents only:
         *     a deleted one is never listed, even if answers cited it.
         *
         *     **These figures are not anonymous, and no such guarantee is given (TD-069, open).** The minimum
         *     group counts who contributed, so: two windows can be subtracted; the rates can give the size of a
         *     withheld week; the totals and rates can be subtracted from the document figures, which gives or
         *     bounds groups of few students; `active_students` against the weekly cells bounds who asked in
         *     some weeks only; when the counted group is the whole class, one response says something about each
         *     enrolled student; a rate of 0 or 1 says the same about every counted student;
         *     `enrolled_students` minus `active_students` can show that exactly one enrolled student asked
         *     nothing, though not which one; one
         *     student can be most of a figure or of one side of a rate; two reads can be
         *     compared after an erasure or a deletion; and a teacher can pad a group with accounts (TD-071).
         */
        get: {
            parameters: {
                query?: {
                    /** @description First day of the window (default, 12 weeks ending with the week of `end`, which is cut at the last week that has ended) */
                    start?: string;
                    /** @description Last day of the window (default and maximum, the last Sunday that has passed, in UTC) */
                    end?: string;
                    granularity?: "week";
                };
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Aggregate activity */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["ActivityResponse"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                422: components["responses"]["ValidationError"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/activity/topics": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
            };
            cookie?: never;
        };
        /**
         * Most cited topics of a subject for its owning teacher (disabled by default)
         * @description Up to five topics of the PDF material of the subject, ordered by the number of answers that cited a
         *     fragment of the topic's document on one of its pages (an answer counts once per topic, and once in
         *     each topic it cites, so the figures do not add up). It is not a measure of difficulty or of
         *     understanding. Answers whose sources were only retrieved do not count.
         *
         *     Switched off unless `TEACHER_ACTIVITY_ENABLED` and `TEACHER_TOPICS_ENABLED` are both `true` (default
         *     `false`): while off a teacher gets 404; a student or an anonymous caller is refused (403, 401)
         *     whatever the settings are. Another teacher's subject and an unknown or malformed id answer the same
         *     404. **No request parameter exists**: the window is the default one of the activity read (only ended
         *     weeks, at most 12, only after the last unenrolment), and with no whole week (`weeks` 0) no message is
         *     read and `topics` is empty.
         *
         *     A topic appears only with at least `minimum_group` (5) distinct students behind it, and none appears
         *     when the subject has fewer active students; the response never says how many were withheld. Topics of
         *     different documents are never added: `also_in` only names the other current documents with a topic of
         *     the same title. A document whose page ranges changed after its first topics counts only the weeks that
         *     start after the week of the change (`counted_since`, `restarted_documents`).
         *     `documents_without_topics` lists ready documents with no topic (`not_defined`) or without page
         *     numbers (`no_pages`). Nothing is stored by the read; no field holds message text or anything about a
         *     student.
         *
         *     **These figures are not anonymous (open risks, `docs/technical-debt.md`).** With student accounts it
         *     controls, a teacher can learn which topic one student's answers cited, down to a single page.
         */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Topic ranking */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["TopicRankingResponse"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/activity/signals": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
            };
            cookie?: never;
        };
        /**
         * Topics worth reviewing for the owning teacher (experimental, disabled by default)
         * @description Per topic of the PDF material, how many students asked about it and how many of them wrote at least
         *     once a phrase of a fixed Spanish catalogue: that something was not understood or does not work out,
         *     or a request to be told again. **Something to check with the class, never a finding**: the catalogue
         *     and its rules are not validated pedagogically, miss many ways of saying it and can count students who
         *     meant something else. Common denials ("no estoy perdido") are not counted; other ways of denying may
         *     be. Of a question over 600 characters only the first and last 300 are read. A question without a subject of its own takes only the topics
         *     of the previous turn of its conversation, at most `inheritance_gap_minutes` earlier, and has none
         *     otherwise; any other question takes the topics of the pages its answer cited.
         *
         *     Switched off unless `TEACHER_ACTIVITY_ENABLED`, `TEACHER_TOPICS_ENABLED` and `TEACHER_SIGNALS_ENABLED`
         *     are all `true` (default `false`): while off a teacher gets 404; a student or an anonymous caller is
         *     refused (403, 401) whatever the settings are. Another teacher's subject and an unknown or malformed id
         *     answer the same 404. **No request parameter exists**: the window is the one of the topic ranking, and
         *     with no whole week, no topic or fewer than twice `minimum_group` students asking, no text is read.
         *
         *     A topic is listed only with at least `minimum_group` (5) students with a signal and as many without;
         *     the response says nothing about the others. Topics are ordered by document and page, never by the
         *     figures. Computed on read and stored nowhere; only the text of questions is analysed (of answers only
         *     their citation markers); no text of a question or an answer, no student identifier and no per-student
         *     figure is returned. Nothing is sent to a model or an external service.
         *
         *     **These figures are not anonymous (open risks, `docs/technical-debt.md`).** With accounts it controls,
         *     or by comparing reads of different weeks, a teacher can learn that one student asked about a topic and
         *     wrote a phrase of the catalogue. Use with fictitious data only.
         */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Topics worth reviewing */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["LearningSignalsResponse"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/preferences": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
            };
            cookie?: never;
        };
        /**
         * Read the caller's explanation preferences of an enrolled subject (experimental, disabled by default)
         * @description Role student, enrolled in the subject. Both choices are `null` and `updated_at` is `null` when nothing is
         *     stored. Switched off unless `STUDENT_PREFERENCES_ENABLED` is `true` (default `false`): while off a student
         *     gets 404; a teacher or an anonymous caller is refused (403, 401) whatever the setting is. A student who is
         *     not enrolled and an unknown subject answer the same 404; a malformed identifier is a 422. No
         *     consent is needed to read, so a student who withdrew can still see what is stored.
         */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description The stored choices, or both null */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["PreferencesResponse"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                422: components["responses"]["ValidationError"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        /**
         * Replace the caller's explanation preferences of an enrolled subject (experimental, disabled by default)
         * @description Replaces both choices; a missing key counts as `null`, and a body with both `null` leaves no record and
         *     answers 200 with the nulls. Only closed values are accepted: any other value, an unknown field or a wrong
         *     type is a 422 that does not echo the value. The student is always the owner of the token. Order of the
         *     checks: role (401, 403), switch (404), consent (403 `CONSENT_REQUIRED`, before the enrolment check, as in the
         *     chat), enrolment (404). The answer is the stored representation, written and committed before it is sent;
         *     500 means the write was refused and nothing is stored, 503 that the outcome is unknown.
         *     The choices only select constant sentences of the prompt of the chat; they change neither retrieval nor
         *     sources. They are removed with the unenrolment, the account or the subject.
         */
        put: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                };
                cookie?: never;
            };
            requestBody: {
                content: {
                    "application/json": components["schemas"]["PreferencesUpdate"];
                };
            };
            responses: {
                /** @description The stored choices (both null when none remains) */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["PreferencesResponse"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                422: components["responses"]["ValidationError"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        post?: never;
        /**
         * Delete the caller's explanation preferences of an enrolled subject
         * @description Role student, enrolled in the subject. Answers 204 also when nothing is stored. It needs no consent and keeps
         *     working while `STUDENT_PREFERENCES_ENABLED` is `false`. A student who is not enrolled gets 404.
         */
        delete: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description The choices of this subject deleted (or none stored) */
                204: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content?: never;
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                422: components["responses"]["ValidationError"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/documents/{document_id}/topics": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
                document_id: string;
            };
            cookie?: never;
        };
        /**
         * Topics of one document (owner teacher, disabled by default)
         * @description The stored topics with their page ranges, the highest page with text and the revision to write on.
         *     Pages are positions in the file (1-based), not printed page numbers. Reading stores nothing. Switched
         *     off as the topic ranking; another teacher, a document of another subject and an unknown or malformed
         *     id answer the same 404.
         */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                    document_id: string;
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Topics of the document */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["DocumentTopicsResponse"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        /**
         * Replace the topics of one document (owner teacher, disabled by default)
         * @description Replaces the whole set. Only a ready PDF with page numbers accepts topics. 0 to 100 topics; titles of
         *     1 to 200 characters (code points) on one line, with at least one visible character and without control or direction characters (spaces are collapsed);
         *     `1 <= start_page <= end_page <= last_page`; when the page ranges differ from the stored ones they may
         *     not overlap. `revision` is the one that was read (0 when the document never had topics).
         *
         *     The first set counts every citation in the ranking window. **Any later change of page ranges**
         *     (add, remove, move, split, merge, clear) makes the document count only the weeks that start after the
         *     week of the change; the limit never moves back. A change of titles only moves nothing. A write that
         *     changes nothing keeps the revision.
         */
        put: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                    document_id: string;
                };
                cookie?: never;
            };
            requestBody: {
                content: {
                    "application/json": components["schemas"]["DocumentTopicsUpdate"];
                };
            };
            responses: {
                /** @description The stored topics */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["DocumentTopicsResponse"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                /** @description Error code `CONFLICT`; `details.reason` is `stale`, `not_ready` or `no_pages` */
                409: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                /** @description Error code `VALIDATION_ERROR`; an invalid body, or `details.reason` `overlap` or `page_range` */
                422: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/documents/{document_id}/practice-questions": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
                document_id: string;
            };
            cookie?: never;
        };
        /**
         * Questions of one document (owner teacher, disabled by default)
         * @description Drafts and published questions in creation order, with their sources. Switched off unless
         *     `PRACTICE_QUESTIONS_ENABLED` is on. Students have their own routes, `/subjects/{subject_id}/practice`.
         */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                    document_id: string;
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description The questions */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["PracticeQuestionList"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        put?: never;
        /**
         * Generate draft questions from one document (owner teacher, disabled by default)
         * @description Generates up to `count` multiple-choice drafts from the fragments of a ready document, or of one of
         *     its topics. At most 20 fragments and 12000 characters are sent to the model, with the number of
         *     questions and the fixed description of the expected structure, and nothing else. An answer that
         *     repeats the fixed instructions is refused as a whole (502 `LLM_INVALID_OUTPUT`). Items that break
         *     a rule are discarded and counted, among them an item with an option that only refers to other
         *     options ("all of the above" and similar, in Spanish or English) and an item with a link (a
         *     scheme with `://`, `www.` or `mailto:`) in any field; when none is left the response is 502.
         *     The teacher's own edit has neither restriction. The options of each draft are stored in a random order. A
         *     question whose text the bank of the document already holds (ignoring case, accents, sentence
         *     punctuation and spacing) is not added and is counted in `duplicates`. A document holds at most
         *     100 questions. Rate limited per teacher account. Nothing is published.
         */
        post: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                    document_id: string;
                };
                cookie?: never;
            };
            requestBody: {
                content: {
                    "application/json": components["schemas"]["PracticeGenerationRequest"];
                };
            };
            responses: {
                /** @description The stored drafts */
                201: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["PracticeGenerationResponse"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                /** @description Error code `CONFLICT`; `details.reason` is `not_ready`, `no_material` or `limit_reached` */
                409: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                /** @description Error code `VALIDATION_ERROR` */
                422: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                /** @description Error code `RATE_LIMITED` */
                429: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                500: components["responses"]["InternalError"];
                /** @description Error code `LLM_UNAVAILABLE`, `LLM_BLOCKED` or `LLM_INVALID_OUTPUT`; nothing is stored */
                502: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/practice": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
            };
            cookie?: never;
        };
        /**
         * List the documents with published questions (enrolled student)
         * @description Switched off unless `PRACTICE_QUESTIONS_ENABLED` and `STUDENT_PRACTICE_ENABLED` are both on
         *     (404). Only documents with at least one published question, by file name. Requires the
         *     current privacy-policy consent. No model call.
         */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description The documents */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["StudentPracticeDocumentList"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                /** @description Error code `FORBIDDEN` (not a student) or `CONSENT_REQUIRED` */
                403: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                404: components["responses"]["NotFound"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/practice/{document_id}": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
                document_id: string;
            };
            cookie?: never;
        };
        /**
         * Read the published questions of one document (enrolled student)
         * @description Published questions in creation order, each with its revision and correct option: the
         *     answer is checked in the browser and is sent only if the student saves the practice (the
         *     attempts route). Drafts are never included. Not
         *     enrolled, another subject, unknown, or nothing published are the same 404. Same switches and
         *     consent as the list.
         */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                    document_id: string;
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description The questions */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["StudentPracticeQuestionList"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                /** @description Error code `FORBIDDEN` (not a student) or `CONSENT_REQUIRED` */
                403: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                404: components["responses"]["NotFound"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/practice/{document_id}/attempts": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
                document_id: string;
            };
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Save and grade a practice (enrolled student)
         * @description Off unless `PRACTICE_QUESTIONS_ENABLED`, `STUDENT_PRACTICE_ENABLED` and
         *     `PRACTICE_HISTORY_ENABLED` are on. The server grades from the stored questions; only
         *     published questions of the document at the answered revision count, the rest are
         *     reported as skipped. The same `attempt_key` stores once. At 50 attempts per student and
         *     document the oldest is removed. Requires current consent. No model call.
         */
        post: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                    document_id: string;
                };
                cookie?: never;
            };
            requestBody: {
                content: {
                    "application/json": components["schemas"]["AttemptSubmission"];
                };
            };
            responses: {
                /** @description Already saved with this attempt key */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["AttemptSaved"];
                    };
                };
                /** @description Saved and graded */
                201: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["AttemptSaved"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                /** @description Error code `FORBIDDEN` (not a student) or `CONSENT_REQUIRED` */
                403: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                404: components["responses"]["NotFound"];
                /** @description Error code `CONFLICT`; `details.reason` is `questions_changed` or `attempt_key_reused` */
                409: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                /** @description Error code `VALIDATION_ERROR` */
                422: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                /** @description Error code `RATE_LIMITED` */
                429: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/practice-history": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
            };
            cookie?: never;
        };
        /**
         * List the caller's saved attempts of a subject, newest first
         * @description Needs the three practice switches (404) and enrolment in the subject. Consent is not
         *     required to read what was saved.
         */
        get: {
            parameters: {
                query?: {
                    limit?: number;
                    offset?: number;
                    /** @description Only the attempts of this document; `total` counts only them. The practice screen uses it to warn before the oldest of 50 is removed. */
                    document_id?: string;
                };
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description A page of attempts */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["AttemptList"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                /** @description Error code `FORBIDDEN` (not a student) */
                403: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                404: components["responses"]["NotFound"];
                /** @description Error code `VALIDATION_ERROR` */
                422: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        put?: never;
        post?: never;
        /**
         * Delete the caller's saved attempts of a subject
         * @description Works with the switches off, without enrolment and without consent.
         */
        delete: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Deleted */
                204: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content?: never;
                };
                401: components["responses"]["Unauthorized"];
                /** @description Error code `FORBIDDEN` (not a student) */
                403: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                404: components["responses"]["NotFound"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/practice-history/{attempt_id}": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
                attempt_id: string;
            };
            cookie?: never;
        };
        /**
         * Read one of the caller's saved attempts
         * @description Needs the three practice switches (404) and enrolment in the subject. Consent is not
         *     required to read what was saved.
         *     The text of a question is included only while it is published at the answered revision.
         */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                    attempt_id: string;
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description The attempt with its answers */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["AttemptDetail"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                /** @description Error code `FORBIDDEN` (not a student) */
                403: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                404: components["responses"]["NotFound"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        put?: never;
        post?: never;
        /**
         * Delete one of the caller's saved attempts
         * @description Works with the switches off, without enrolment and without consent.
         */
        delete: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                    attempt_id: string;
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Deleted */
                204: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content?: never;
                };
                401: components["responses"]["Unauthorized"];
                /** @description Error code `FORBIDDEN` (not a student) */
                403: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                404: components["responses"]["NotFound"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/practice-progress": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
            };
            cookie?: never;
        };
        /**
         * Cumulative figures of the caller's saved practice in a subject
         * @description Needs the three practice switches (404) and enrolment in the subject. Consent is not
         *     required to read what was saved.
         *     Each question counts once, with its latest stored answer.
         */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Cumulative figures */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["ProgressResponse"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                /** @description Error code `FORBIDDEN` (not a student) */
                403: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                404: components["responses"]["NotFound"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/practice-recommendations": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
            };
            cookie?: never;
        };
        /**
         * What the caller could practise next in a subject, by four fixed rules
         * @description Needs the five switches (`PRACTICE_QUESTIONS_ENABLED`, `STUDENT_PRACTICE_ENABLED`,
         *     `PRACTICE_HISTORY_ENABLED`, `LEARNING_PROGRESS_ENABLED` and
         *     `ADAPTIVE_RECOMMENDATIONS_ENABLED`; `404` otherwise) and enrolment in the subject. Consent is
         *     not required. Derived on reading from the caller's own saved practice and the published
         *     questions; nothing is stored, no model is called and nothing is sent to a provider.
         *     `reinforce` and `look` count only answers to questions that are published when the route is
         *     read; answers to deleted or draft questions stay stored and keep appearing in the history,
         *     so these figures can differ from the cumulative figures.
         *     Rules, in this order: `reinforce` (a topic with at least 3 distinct answered questions of
         *     which half or more are wrong in their latest answer), `look` (a topic with something wrong
         *     that does not reach that bar; `few` when fewer than 3 were answered), `continue` (a document
         *     the caller has practised with published questions not answered at their current revision) and
         *     `start` (a document with published questions and no saved attempt of the caller). Within a
         *     kind the lower share of right answers, or the more questions left, comes first, then file
         *     name, title and identifier. At most 5 items are returned; `total` counts all that qualify.
         *     With no saved attempt in the subject the list is empty and `attempts` is `0`. An unknown or
         *     foreign subject is the same `404`; a malformed one has the same status and error code.
         */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description The recommendations */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["RecommendationsResponse"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                /** @description Error code `FORBIDDEN` (not a student) */
                403: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                404: components["responses"]["NotFound"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/practice-evolution/{document_id}": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
                document_id: string;
            };
            cookie?: never;
        };
        /**
         * Evolution and coverage of the caller's saved practice of one document
         * @description Needs the four switches (`PRACTICE_QUESTIONS_ENABLED`, `STUDENT_PRACTICE_ENABLED`,
         *     `PRACTICE_HISTORY_ENABLED` and `LEARNING_PROGRESS_ENABLED`; `404` otherwise) and enrolment in
         *     the subject. Consent is not required. Derived on reading; nothing is stored.
         *     One point per saved attempt in time order, with its own (session) result and the cumulative
         *     result after it (each distinct question counts once, with its latest answer so far).
         *     `change_points` is the difference between the latest and the first cumulative percentage
         *     and is `null` with fewer than 3 attempts. `coverage.answered` counts the published
         *     questions answered at their current revision. An unknown or foreign document is the same
         *     `404`.
         */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                    document_id: string;
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description The series of the document */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["EvolutionResponse"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                /** @description Error code `FORBIDDEN` (not a student) */
                403: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                404: components["responses"]["NotFound"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/users/me/practice-overview": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Subjects where the caller has saved practice, most recently practised first
         * @description Needs the four switches (`404` otherwise). Lists only subjects where the student is still
         *     enrolled; the figures are the cumulative ones of `practice-progress`. Consent is not
         *     required. Derived on reading; nothing is stored.
         */
        get: {
            parameters: {
                query?: {
                    limit?: number;
                    offset?: number;
                };
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description A page of subjects */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["OverviewResponse"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                /** @description Error code `FORBIDDEN` (not a student) */
                403: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                404: components["responses"]["NotFound"];
                422: components["responses"]["ValidationError"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/users/me/practice-history": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /**
         * Delete all of the caller's saved attempts
         * @description Works with the switches off, without enrolment and without consent.
         */
        delete: {
            parameters: {
                query?: never;
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Deleted */
                204: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content?: never;
                };
                401: components["responses"]["Unauthorized"];
                /** @description Error code `FORBIDDEN` (not a student) */
                403: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/practice-questions/{question_id}": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
                question_id: string;
            };
            cookie?: never;
        };
        get?: never;
        /**
         * Edit a question; it returns to draft (owner teacher)
         * @description Replaces the texts and the correct option. `revision` is the one that was read.
         */
        put: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                    question_id: string;
                };
                cookie?: never;
            };
            requestBody: {
                content: {
                    "application/json": components["schemas"]["PracticeQuestionEdit"];
                };
            };
            responses: {
                /** @description The question, as a draft */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["PracticeQuestionView"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                /** @description Error code `CONFLICT`; `details.reason` is `stale` */
                409: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                /** @description Error code `VALIDATION_ERROR` */
                422: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        post?: never;
        /**
         * Delete a question (owner teacher)
         * @description Removes the question and its source references. `revision` is the one that was read.
         */
        delete: {
            parameters: {
                query: {
                    revision: number;
                };
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                    question_id: string;
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Deleted */
                204: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content?: never;
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                /** @description Error code `CONFLICT`; `details.reason` is `stale` */
                409: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                /** @description Error code `VALIDATION_ERROR` */
                422: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/practice-questions/{question_id}/publish": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
                question_id: string;
            };
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Publish a reviewed question (owner teacher)
         * @description Publishing a published question changes nothing.
         */
        post: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                    question_id: string;
                };
                cookie?: never;
            };
            requestBody: {
                content: {
                    "application/json": components["schemas"]["PracticeRevisionBody"];
                };
            };
            responses: {
                /** @description The question */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["PracticeQuestionView"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                /** @description Error code `CONFLICT`; `details.reason` is `stale` */
                409: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                /** @description Error code `VALIDATION_ERROR` */
                422: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/practice-questions/{question_id}/unpublish": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
                question_id: string;
            };
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Return a question to draft (owner teacher)
         * @description Returning a draft to draft changes nothing.
         */
        post: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                    question_id: string;
                };
                cookie?: never;
            };
            requestBody: {
                content: {
                    "application/json": components["schemas"]["PracticeRevisionBody"];
                };
            };
            responses: {
                /** @description The question */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["PracticeQuestionView"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                /** @description Error code `CONFLICT`; `details.reason` is `stale` */
                409: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                /** @description Error code `VALIDATION_ERROR` */
                422: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/documents": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                subject_id: components["parameters"]["SubjectId"];
            };
            cookie?: never;
        };
        /** List documents of a subject with processing status (owner teacher) */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Documents */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Document"][];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
            };
        };
        put?: never;
        /**
         * Upload course material (owner teacher)
         * @description Accepts PDF, plain text (`.txt`) or Markdown (`.md`) up to `MAX_UPLOAD_MB` (10 MB by default, measured on
         *     the bytes actually received). The type is decided from the extension and the content, never from the
         *     client `Content-Type`; the file name is cleaned (last path component, no control or bidirectional
         *     characters, at most 255 characters).
         *
         *     The `202` is a promise: the document (`status: pending`), its processing job and the uploaded bytes are
         *     committed together before the response is sent. A separate worker then extracts, chunks and embeds the
         *     text; the client polls `GET /subjects/{subject_id}/documents` until the document is `ready` or `failed`.
         *     A failed document carries a stable `error_code` and a fixed `error_message`. The original file is never
         *     kept after processing.
         *
         *     Authentication, role and ownership are decided before the body is read. Errors: `413` as soon as more than
         *     the limit has been received (also without `Content-Length`); `415` for a type that is not allowed or does
         *     not match its content (including invalid UTF-8 or NUL bytes in text); `422` with
         *     `details.reason` = `MALFORMED_MULTIPART`, `FILE_PART_MISSING`, `UNEXPECTED_FIELDS`, `EMPTY_FILE` or
         *     `INVALID_FILENAME`; `408` when a client that stays connected does not send the body in time (nothing can
         *     be promised to a client that has already closed the connection; in that case nothing is stored);
         *     `409` when the subject already holds `MAX_DOCUMENTS_PER_SUBJECT` documents; `429` above the upload rate
         *     limit; `503` when the ingestion queue is full, too many uploads are being received, or the upload cannot be
         *     stored (all with a fixed message).
         */
        post: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                };
                cookie?: never;
            };
            requestBody: {
                content: {
                    "multipart/form-data": {
                        /**
                         * Format: binary
                         * @description Exactly one non-empty file part named `file`; no other fields are accepted
                         */
                        file: string;
                    };
                };
            };
            responses: {
                /** @description Upload accepted; the document is durable and `pending` */
                202: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Document"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                /** @description A client that stayed connected did not send the body in time (error code `REQUEST_TIMEOUT`); nothing was stored */
                408: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                /** @description The subject already holds the maximum number of documents (error code `DOCUMENT_QUOTA_EXCEEDED`) */
                409: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                /** @description File too large (error code `PAYLOAD_TOO_LARGE`) */
                413: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                /** @description Unsupported file type or content that does not match the type (error code `UNSUPPORTED_MEDIA_TYPE`) */
                415: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                /**
                 * @description Invalid multipart request (error code `VALIDATION_ERROR`). `details.reason` is one of
                 *     `MALFORMED_MULTIPART`, `FILE_PART_MISSING`, `UNEXPECTED_FIELDS`, `EMPTY_FILE`, `INVALID_FILENAME`.
                 */
                422: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                /** @description Upload rate limit exceeded (error code `RATE_LIMITED`) */
                429: {
                    headers: {
                        /** @description Seconds to wait before retrying */
                        "Retry-After"?: number;
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                /** @description The ingestion queue is full or too many uploads are in progress (error code `INGESTION_QUEUE_FULL`), or the upload could not be stored (error code `SERVICE_UNAVAILABLE`) */
                503: {
                    headers: {
                        /** @description Seconds to wait before retrying */
                        "Retry-After"?: number;
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
            };
        };
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/subjects/{subject_id}/documents/{document_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /**
         * Delete a document and its chunks (owner teacher)
         * @description Also valid while the document is being processed; the job and any temporary bytes are removed with it
         */
        delete: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    subject_id: components["parameters"]["SubjectId"];
                    document_id: string;
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Document deleted */
                204: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content?: never;
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/chat": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Ask the assistant a question about a subject (role student, enrolled, consent recorded)
         * @description Retrieval is restricted to chunks of `subject_id`. If `conversation_id` is given it must belong to the
         *     caller AND to the same `subject_id`. When no chunk reaches the relevance threshold the response has
         *     `no_material=true`, empty `sources`, and the LLM is not called.
         *     A subject that does not exist is 404 and a subject the student is not enrolled in is 403, so a
         *     student can learn whether a subject identifier exists (accepted, TD-061).
         */
        post: {
            parameters: {
                query?: never;
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody: {
                content: {
                    /**
                     * @example {
                     *       "subject_id": "b2c3d4e5-1111-2222-3333-abcdef123456",
                     *       "message": "What is the difference between RAG and fine-tuning?"
                     *     }
                     */
                    "application/json": {
                        /** Format: uuid */
                        subject_id: string;
                        /** Format: uuid */
                        conversation_id?: string | null;
                        message: string;
                    };
                };
            };
            responses: {
                /** @description Assistant answer */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["ChatResponse"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                422: components["responses"]["ValidationError"];
                /** @description Chat rate limit exceeded (error code `RATE_LIMITED`) */
                429: {
                    headers: {
                        /** @description Seconds to wait before retrying */
                        "Retry-After"?: number;
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                500: components["responses"]["InternalError"];
                /** @description LLM provider failed or blocked the answer (retryable) */
                502: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Error"];
                    };
                };
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/conversations": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List the caller's conversations, optionally filtered by subject (role student) */
        get: {
            parameters: {
                query?: {
                    subject_id?: string;
                };
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Conversations */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Conversation"][];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
            };
        };
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/conversations/{conversation_id}/messages": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Messages of one of the caller's conversations, with sources */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    conversation_id: components["parameters"]["ConversationId"];
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Messages ordered by creation time */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["Message"][];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
            };
        };
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/conversations/{conversation_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /** Permanently delete one of the caller's conversations and its messages */
        delete: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    conversation_id: components["parameters"]["ConversationId"];
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Conversation deleted */
                204: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content?: never;
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/admin/llm-usage": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Aggregated language model usage for an administrator (disabled by default)
         * @description Figures of the model calls recorded by the chat, aggregated by UTC day and model, with the status of
         *     the configured budget (change `llm-usage-dashboard`). Only an `admin`: a student or a teacher gets
         *     403 and an anonymous caller 401, whatever the settings are. Switched off unless
         *     `LLM_USAGE_DASHBOARD_ENABLED` is `true` (default `false`): while off an administrator gets 404.
         *
         *     No record, identifier or hour is returned, and nothing about a person, subject or conversation.
         *     A figure that is not known is `null`, never zero. **Costs are estimates** from the configured
         *     prices, not a bill, and a sum leaves out the calls counted in `calls_without_cost`. `totals` and
         *     `days` count calls to the provider; calls of the fake model appear in `rows` and in
         *     `fake_model_calls`. `models` and `budget` do not depend on the filters. A limit does not block
         *     the chat. With `recording` false the current calls are not in the figures, and no limit is
         *     reported as `within`. A limit that the known consumption does not exceed is `cannot_be_checked`, not
         *     `within`, when a call it covers lacks a figure it needs: the attempt count for the daily limit; the
         *     price, or input or output tokens that have a price above zero, for the monthly one.
         */
        get: {
            parameters: {
                query?: {
                    /** @description First UTC day, inclusive; by default 29 days before `to`, inside the retention */
                    from?: string;
                    /** @description Last UTC day, inclusive; today by default, never in the future */
                    to?: string;
                    /** @description Exact model name, without control characters */
                    model?: string;
                };
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Aggregated figures */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["LlmUsageResponse"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                422: components["responses"]["ValidationError"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/admin/rag-quality/runs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Stored evaluation runs of the RAG for an administrator (disabled by default)
         * @description Judged evaluation results of the fictitious golden set that ship with the backend (change
         *     `ai-quality-dashboard`): no model is called and nothing is written. Only an `admin`: a student or a
         *     teacher gets 403 and an anonymous caller 401, whatever the settings are. Switched off unless
         *     `AI_QUALITY_DASHBOARD_ENABLED` is `true` (default `false`): while off an administrator gets 404.
         *     No text of a question, answer, reference or source is returned. Means are of the answered cases;
         *     abstentions are counted apart. A value that was never recorded is `null`, never zero. A stored
         *     result that cannot be read is left out and counted in `unreadable_count`.
         */
        get: {
            parameters: {
                query?: {
                    engine?: "ragas" | "deepeval";
                };
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Runs, newest first */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["RunList"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                422: components["responses"]["ValidationError"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/admin/rag-quality/runs/{run_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One evaluation run with its cases (administrator)
         * @description Same access rules as the list. The DeepEval score of an abstention is not returned
         *     (`score: null`, `withheld: abstention`).
         */
        get: {
            parameters: {
                query?: never;
                header?: never;
                path: {
                    run_id: string;
                };
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description The run */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["RunDetail"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                422: components["responses"]["ValidationError"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/admin/rag-quality/comparison": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Comparison of two compatible evaluation runs (administrator)
         * @description Same access rules as the list. Runs are compared only when engine, engine version, judge model,
         *     golden set digest, reference digest, metric settings and endpoint kind are equal; otherwise
         *     `incompatible` names the fields and no difference is returned. `changes` lists cases to review: a
         *     score that moved more than the calibrated noise of its metric and series (zero if none) or is no longer scored.
         *     The same run twice is 422.
         */
        get: {
            parameters: {
                query: {
                    baseline: string;
                    run: string;
                };
                header?: never;
                path?: never;
                cookie?: never;
            };
            requestBody?: never;
            responses: {
                /** @description Differences, or why there are none */
                200: {
                    headers: {
                        [name: string]: unknown;
                    };
                    content: {
                        "application/json": components["schemas"]["RunComparison"];
                    };
                };
                401: components["responses"]["Unauthorized"];
                403: components["responses"]["Forbidden"];
                404: components["responses"]["NotFound"];
                422: components["responses"]["ValidationError"];
                500: components["responses"]["InternalError"];
                503: components["responses"]["ServiceUnavailable"];
            };
        };
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        UsageErrors: {
            blocked: number;
            empty: number;
            timeout: number;
            provider_error: number;
        };
        UsageTotals: {
            calls: number;
            failures: number;
            errors: components["schemas"]["UsageErrors"];
            /** @description Extra provider requests of the counted calls */
            retries: number | null;
            calls_without_attempts: number;
            input_tokens: number | null;
            output_tokens: number | null;
            calls_without_tokens: number;
            /** @description Estimate; null when no call can be priced */
            estimated_cost_usd: number | null;
            calls_without_cost: number;
            latency_avg_ms: number | null;
            latency_max_ms: number | null;
        };
        UsageDay: {
            calls: number;
            failures: number;
            errors: components["schemas"]["UsageErrors"];
            /** @description Extra provider requests of the counted calls */
            retries: number | null;
            calls_without_attempts: number;
            input_tokens: number | null;
            output_tokens: number | null;
            calls_without_tokens: number;
            /** @description Estimate; null when no call can be priced */
            estimated_cost_usd: number | null;
            calls_without_cost: number;
            latency_avg_ms: number | null;
            latency_max_ms: number | null;
            /** Format: date */
            day: string;
        };
        UsageModelDay: {
            calls: number;
            failures: number;
            errors: components["schemas"]["UsageErrors"];
            /** @description Extra provider requests of the counted calls */
            retries: number | null;
            calls_without_attempts: number;
            input_tokens: number | null;
            output_tokens: number | null;
            calls_without_tokens: number;
            /** @description Estimate; null when no call can be priced */
            estimated_cost_usd: number | null;
            calls_without_cost: number;
            latency_avg_ms: number | null;
            latency_max_ms: number | null;
            /** Format: date */
            day: string;
            model: string;
            /** @enum {string} */
            backend: "gemini" | "fake";
        };
        UsageBudget: {
            /** Format: date */
            day: string;
            /** @description At least this many */
            requests_today: number;
            requests_today_uncounted: number;
            daily_requests_limit: number | null;
            /** @enum {string} */
            daily_status: "within" | "passed" | "not_configured" | "cannot_be_checked";
            /** Format: date */
            month_start: string;
            month_cost_usd: number | null;
            month_calls_without_cost: number;
            monthly_cost_limit_usd: number | null;
            /** @enum {string} */
            monthly_status: "within" | "passed" | "not_configured" | "cannot_be_checked";
        };
        LlmUsageResponse: {
            /** Format: date */
            first_day: string;
            /** Format: date */
            last_day: string;
            model: string | null;
            retention_days: number;
            /** @description Whether the chat records calls now (`LLM_USAGE_METERING_ENABLED`) */
            recording: boolean;
            models: string[];
            fake_model_calls: number;
            totals: components["schemas"]["UsageTotals"];
            days: components["schemas"]["UsageDay"][];
            rows: components["schemas"]["UsageModelDay"][];
            budget: components["schemas"]["UsageBudget"];
        };
        VersionedDigest: {
            version: string;
            digest: string;
        };
        JudgeTokens: {
            input: number;
            output: number;
        };
        MetricAggregate: {
            mean: number | null;
            scored: number;
            total: number;
        };
        Controls: {
            detected: number;
            total: number;
        };
        LabelAgreement: {
            agreed: number;
            total: number;
            /** @enum {string} */
            labels_origin: "ai_assisted" | "human";
        };
        RunSummary: {
            run_id: string;
            /** Format: date */
            date: string;
            revision: string;
            /** @enum {string} */
            engine: "ragas" | "deepeval";
            engine_version: string;
            judge_model: string;
            generator_model: string;
            endpoint: string;
            trial_passed: boolean | null;
            golden_set: components["schemas"]["VersionedDigest"];
            references: components["schemas"]["VersionedDigest"];
            /** @description Opaque. Two runs share it exactly when they are comparable */
            series: string;
            is_baseline: boolean;
            /** @enum {string|null} */
            decision: "go_limited" | null;
            /** @description Requests to the judge */
            requests: number;
            judge_tokens: components["schemas"]["JudgeTokens"];
            retries: number | null;
            /** @description Not recorded by the current format */
            generation_latency_ms: number | null;
            controls: components["schemas"]["Controls"] | null;
            label_agreement: components["schemas"]["LabelAgreement"] | null;
            aggregates: {
                [key: string]: components["schemas"]["MetricAggregate"];
            };
            case_count: number;
            answered_count: number;
            abstention_count: number;
            not_scored_count: number;
            assessment: components["schemas"]["Assessment"];
        };
        RunList: {
            runs: components["schemas"]["RunSummary"][];
            unreadable_count: number;
        };
        CaseMetric: {
            metric: string;
            score: number | null;
            not_scored_reason: string | null;
            /** @enum {string|null} */
            withheld: "abstention" | null;
        };
        CaseResult: {
            case_id: string;
            kind: string;
            abstention: boolean;
            /** @description Says the material lacks it and then more; judged and in the means. False for results recorded without the flag */
            partial_refusal: boolean;
            error_types: string[];
            /**
             * @description An empty error_types means no error only when recorded.
             * @enum {string}
             */
            classification: "recorded" | "not_classified" | "not_performed";
            metrics: components["schemas"]["CaseMetric"][];
        };
        RunDetail: {
            run_id: string;
            /** Format: date */
            date: string;
            revision: string;
            /** @enum {string} */
            engine: "ragas" | "deepeval";
            engine_version: string;
            judge_model: string;
            generator_model: string;
            endpoint: string;
            trial_passed: boolean | null;
            golden_set: components["schemas"]["VersionedDigest"];
            references: components["schemas"]["VersionedDigest"];
            /** @description Opaque. Two runs share it exactly when they are comparable */
            series: string;
            is_baseline: boolean;
            /** @enum {string|null} */
            decision: "go_limited" | null;
            /** @description Requests to the judge */
            requests: number;
            judge_tokens: components["schemas"]["JudgeTokens"];
            retries: number | null;
            /** @description Not recorded by the current format */
            generation_latency_ms: number | null;
            controls: components["schemas"]["Controls"] | null;
            label_agreement: components["schemas"]["LabelAgreement"] | null;
            aggregates: {
                [key: string]: components["schemas"]["MetricAggregate"];
            };
            case_count: number;
            answered_count: number;
            abstention_count: number;
            not_scored_count: number;
            assessment: components["schemas"]["Assessment"];
            metric_settings: {
                [key: string]: string | number | boolean | string[];
            };
            cases: components["schemas"]["CaseResult"][];
        };
        MetricComparison: {
            metric: string;
            baseline_mean: number | null;
            run_mean: number | null;
            noise: number;
            baseline_scored: number;
            baseline_total: number;
            run_scored: number | null;
            run_total: number | null;
            /** @description The answered cases with a score are the same on both sides */
            same_cases: boolean;
        };
        /** @description A run against the one reference run of its comparability series. Only what a run records is observed: a case or score that is not there is a gap, never a loss. `ok` needs complete coverage and calibrated thresholds. */
        Assessment: {
            /** @enum {string} */
            status: "reference" | "no_reference" | "not_comparable" | "regression" | "incomplete" | "uncalibrated" | "review" | "ok";
            reference_run_id: string | null;
            calibrated: boolean;
            /** @description Null when nothing was compared */
            coverage_complete: boolean | null;
            incompatible: string[];
            /** @description Recorded in a lower class than in the reference (answered, then partial refusal, then abstention), or not abstained there and absent because nothing was retrieved */
            lost_answers: string[];
            /** @description The lost answers whose class in this run is partial refusal */
            partial_refusals: string[];
            gained_answers: string[];
            /** @description Reference cases the run does not hold, for a technical or unrecorded reason */
            missing_cases: string[];
            /** @description Why a lost or missing case is not in the run, when recorded */
            absent_reasons: components["schemas"]["AbsentCase"][];
            lost_scores: components["schemas"]["CaseScoreGap"][];
            /** @description Expected for the golden set, or held by another run of the series, and not by the reference */
            reference_missing_cases: string[];
            /** @description Answered cases of the reference without a score */
            reference_unscored: components["schemas"]["CaseScoreGap"][];
            review_cases: components["schemas"]["CaseChange"][];
            metrics: components["schemas"]["AssessedMetric"][];
        };
        AbsentCase: {
            case_id: string;
            /** @enum {string} */
            reason: "retrieved_nothing" | "answer_call_failed" | "not_reproduced" | "not_run";
        };
        CaseScoreGap: {
            case_id: string;
            metric: string;
        };
        /** @description Both means are over the cases answered and scored in both runs. */
        AssessedMetric: {
            metric: string;
            paired_cases: number;
            reference_mean: number | null;
            run_mean: number | null;
            /** @description Null when not calibrated */
            noise: number | null;
            /** @description Accepted drop of the mean */
            threshold: number | null;
        };
        CaseChange: {
            case_id: string;
            metric: string;
            before: number;
            after: number | null;
        };
        RunComparison: {
            baseline_run_id: string;
            run_id: string;
            incompatible: string[];
            metrics: components["schemas"]["MetricComparison"][];
            changes: components["schemas"]["CaseChange"][];
        };
        /** @description Both choices are optional and closed; nothing else is accepted (no free text, no identifier). */
        PreferencesUpdate: {
            /** @enum {string|null} */
            answer_length?: "brief" | "detailed" | null;
            /** @enum {string|null} */
            explanation_style?: "step_by_step" | "with_examples" | null;
        };
        PreferencesResponse: {
            /** Format: uuid */
            subject_id: string;
            /** @enum {string|null} */
            answer_length: "brief" | "detailed" | null;
            /** @enum {string|null} */
            explanation_style: "step_by_step" | "with_examples" | null;
            /**
             * Format: date-time
             * @description When the choices were last replaced; null when nothing is stored.
             */
            updated_at: string | null;
        };
        PracticeGenerationRequest: {
            /** @default 5 */
            count: number;
            /** @description A topic of the document; an unknown or malformed value is 404. */
            topic_id?: string | null;
        };
        PracticeQuestionEdit: {
            revision: number;
            /** @description 1 to 500 characters on one line after collapsing spaces */
            text: string;
            options: string[];
            correct_option: number;
            /** @description 1 to 1000 characters on one line */
            explanation: string;
        };
        PracticeRevisionBody: {
            revision: number;
        };
        PracticeSourceView: {
            page_number: number | null;
            snippet: string;
        };
        /** @description The topic the question was generated from, as it was then. */
        PracticeQuestionTopic: {
            title: string;
            start_page: number;
            end_page: number;
        } | null;
        PracticeQuestionView: {
            /** Format: uuid */
            id: string;
            /** Format: uuid */
            document_id: string;
            /** @enum {string} */
            state: "draft" | "published";
            text: string;
            options: string[];
            correct_option: number;
            explanation: string;
            revision: number;
            topic: components["schemas"]["PracticeQuestionTopic"];
            sources: components["schemas"]["PracticeSourceView"][];
            /** Format: date-time */
            created_at: string;
            /** Format: date-time */
            updated_at: string;
        };
        StudentPracticeDocumentList: {
            items: {
                /** Format: uuid */
                document_id: string;
                filename: string;
                question_count: number;
            }[];
        };
        StudentPracticeQuestionList: {
            filename: string;
            items: components["schemas"]["StudentPracticeQuestion"][];
        };
        StudentPracticeQuestion: {
            /** Format: uuid */
            id: string;
            revision: number;
            text: string;
            options: string[];
            correct_option: number;
            explanation: string;
            topic: components["schemas"]["PracticeQuestionTopic"];
            sources: components["schemas"]["PracticeSourceView"][];
        };
        SubmittedAnswer: {
            /** Format: uuid */
            question_id: string;
            revision: number;
            selected_option: number;
        };
        AttemptSubmission: {
            /** Format: uuid */
            attempt_key: string;
            answers: components["schemas"]["SubmittedAnswer"][];
        };
        AttemptSummary: {
            /** Format: uuid */
            id: string;
            /** Format: uuid */
            document_id: string;
            filename: string;
            /** Format: date-time */
            created_at: string;
            answered: number;
            correct: number;
            percent: number;
        };
        AttemptSaved: {
            attempt: components["schemas"]["AttemptSummary"];
            skipped: number;
            removed_oldest: boolean;
        };
        AttemptList: {
            items: components["schemas"]["AttemptSummary"][];
            total: number;
        };
        AttemptQuestion: {
            text: string;
            options: string[];
            correct_option: number;
            explanation: string;
        };
        AttemptAnswer: {
            /** Format: uuid */
            question_id: string;
            revision: number;
            selected_option: number;
            is_correct: boolean;
            topic: components["schemas"]["PracticeQuestionTopic"] | null;
            question: components["schemas"]["AttemptQuestion"] | null;
        };
        AttemptDetail: {
            /** Format: uuid */
            id: string;
            /** Format: uuid */
            document_id: string;
            filename: string;
            /** Format: date-time */
            created_at: string;
            answered: number;
            correct: number;
            percent: number;
            answers: components["schemas"]["AttemptAnswer"][];
        };
        CumulativeFigures: {
            answered: number;
            correct: number;
            percent: number | null;
        };
        CumulativeTopic: {
            /** Format: uuid */
            document_id: string;
            filename: string;
            title: string | null;
            answered: number;
            correct: number;
            percent: number;
            /** @enum {string} */
            suggestion: "reinforce" | "look" | "none";
            few: boolean;
        };
        ProgressResponse: {
            attempts: number;
            subject: components["schemas"]["CumulativeFigures"];
            topics: components["schemas"]["CumulativeTopic"][];
        };
        EvolutionPoint: {
            /** Format: uuid */
            attempt_id: string;
            /** Format: date-time */
            created_at: string;
            answered: number;
            correct: number;
            session_percent: number;
            cumulative_answered: number;
            cumulative_correct: number;
            cumulative_percent: number;
        };
        Coverage: {
            answered: number;
            published: number;
        };
        EvolutionResponse: {
            /** Format: uuid */
            document_id: string;
            filename: string;
            points: components["schemas"]["EvolutionPoint"][];
            change_points: number | null;
            coverage: components["schemas"]["Coverage"];
        };
        OverviewItem: {
            /** Format: uuid */
            subject_id: string;
            subject_name: string;
            attempts: number;
            /** Format: date-time */
            last_practised_at: string;
            answered: number;
            correct: number;
            percent: number;
        };
        RecommendationItem: {
            /** @enum {string} */
            kind: "reinforce" | "look" | "continue" | "start";
            /** Format: uuid */
            document_id: string;
            filename: string;
            title: string | null;
            answered: number;
            /** @description Only for `reinforce` and `look` */
            correct: number | null;
            /** @description Only for `continue` and `start` */
            published: number | null;
            few: boolean;
        };
        RecommendationsResponse: {
            attempts: number;
            total: number;
            items: components["schemas"]["RecommendationItem"][];
        };
        OverviewResponse: {
            items: components["schemas"]["OverviewItem"][];
            total: number;
        };
        PracticeTopicOption: {
            /** Format: uuid */
            id: string;
            title: string;
            start_page: number;
            end_page: number;
        };
        PracticeQuestionList: {
            /** @description The current topics of the document, to generate from. */
            topics: components["schemas"]["PracticeTopicOption"][];
            items: components["schemas"]["PracticeQuestionView"][];
        };
        PracticeGenerationResponse: {
            items: components["schemas"]["PracticeQuestionView"][];
            /** @description Items of the model that broke a rule or exceeded the count */
            discarded: number;
            /** @description Valid items left out because the bank or the same answer already held the question */
            duplicates: number;
        };
        Error: {
            /**
             * @description Stable machine-readable code. Generic codes: UNAUTHORIZED, FORBIDDEN, NOT_FOUND, METHOD_NOT_ALLOWED,
             *     CONFLICT, VALIDATION_ERROR, INTERNAL_ERROR, SERVICE_UNAVAILABLE. Authentication adds INVALID_CREDENTIALS,
             *     RATE_LIMITED and INVALID_CONSENT_VERSION. Feature changes add their own (e.g. CONSENT_REQUIRED, LLM_UNAVAILABLE).
             *     Document upload adds PAYLOAD_TOO_LARGE (413), UNSUPPORTED_MEDIA_TYPE (415), REQUEST_TIMEOUT (408),
             *     DOCUMENT_QUOTA_EXCEEDED (409) and INGESTION_QUEUE_FULL (503); its 422 keeps VALIDATION_ERROR and puts a
             *     fixed reason in `details.reason`. The failure codes of a document (`Document.error_code`) are a separate,
             *     closed list. Practice question generation adds LLM_INVALID_OUTPUT (502).
             * @example CONSENT_REQUIRED
             */
            code: string;
            message: string;
            details?: {
                [key: string]: unknown;
            } | null;
        };
        RegisterRequest: {
            name: string;
            /**
             * Format: email
             * @description ASCII only (non-ASCII is rejected with 422; use punycode for internationalised domains); stored in lowercase
             */
            email: string;
            /** Format: password */
            password: string;
        };
        TokenResponse: {
            access_token: string;
            /** @example bearer */
            token_type: string;
            /** @description Seconds */
            expires_in: number;
        };
        /** @description Password verified for an administrator; not a session. Only POST /auth/mfa/verify accepts it. */
        MfaChallengeResponse: {
            /** @enum {boolean} */
            mfa_required: true;
            challenge: string;
            /** @description Seconds the challenge is valid */
            expires_in: number;
        };
        User: {
            /** Format: uuid */
            id: string;
            name: string;
            /** Format: email */
            email: string;
            /** @enum {string} */
            role: "teacher" | "student" | "admin";
            /** @description Accepted policy version; null before accepting and after a withdrawal */
            consent_version: string | null;
            /**
             * Format: date-time
             * @description Time of the latest acceptance; kept after a withdrawal
             */
            consent_accepted_at: string | null;
            /**
             * Format: date-time
             * @description Time of the latest withdrawal; cleared by a new acceptance. Consent is valid only if consent_version is the current one
             */
            consent_withdrawn_at: string | null;
        };
        SubjectCreate: {
            /** @description Trimmed single-line text without control or direction characters; unique per teacher (case-sensitive) */
            name: string;
            /** @description Plain text */
            description?: string | null;
        };
        Subject: components["schemas"]["SubjectCreate"] & {
            /** Format: uuid */
            id: string;
            /** Format: uuid */
            teacher_id: string;
            /** Format: date-time */
            created_at: string;
        };
        Enrollment: {
            /** Format: uuid */
            id: string;
            /** Format: uuid */
            subject_id: string;
            /** Format: uuid */
            student_id: string;
            /** Format: email */
            student_email: string;
            /** Format: date-time */
            created_at: string;
        };
        Document: {
            /** Format: uuid */
            id: string;
            /** Format: uuid */
            subject_id: string;
            /** @description Cleaned file name (never used as a path) */
            filename: string;
            /** @description Decided from the content: application/pdf, text/plain or text/markdown */
            content_type: string;
            /** @description Number of bytes received */
            size_bytes: number;
            /**
             * @description `pending` and `processing` until a worker finishes; `ready` (searchable, with chunks) or `failed` (final)
             * @enum {string}
             */
            status: "pending" | "processing" | "ready" | "failed";
            /**
             * @description Stable reason of a `failed` document; null otherwise. Clients translate by code and must not depend on `error_message`. The list is closed; adding a code is a contract change.
             * @enum {string|null}
             */
            error_code?: "NO_EXTRACTABLE_TEXT" | "ENCRYPTED_PDF" | "CORRUPT_FILE" | "TOO_MANY_PAGES" | "TEXT_TOO_LARGE" | "TOO_MANY_CHUNKS" | "PROCESSING_TIMEOUT" | "RESOURCE_LIMIT_EXCEEDED" | "EMBEDDING_FAILED" | "PROCESSING_INTERRUPTED" | "JOB_EXPIRED" | "PROCESSING_FAILED" | null;
            /** @description Fixed English sentence per `error_code`; never contains parser */
            error_message?: string | null;
            chunks_count: number;
            /** Format: date-time */
            created_at: string;
        };
        /**
         * @description Citation of a chunk used for an answer: the chunks whose `[n]` marker the answer contains (a list such as `[1, 2]` or adjacent markers `[1][2]` cite each rank; a range such as `[1-3]` cites none), with
         *     `rank` the retrieval rank of the chunk (ranks can have gaps). An answer with no valid marker lists
         *     every retrieved chunk of its context.
         */
        Source: {
            /** Format: uuid */
            chunk_id?: string | null;
            /** Format: uuid */
            document_id?: string | null;
            filename?: string;
            page_number?: number | null;
            rank?: number;
            /** @description Short excerpt of the chunk */
            snippet?: string;
        };
        /**
         * @example {
         *       "conversation_id": "9a8b7c6d-4444-5555-6666-abcdef123456",
         *       "message_id": "1f2e3d4c-7777-8888-9999-abcdef123456",
         *       "answer": "According to unit 1, RAG retrieves context at query time without changing model weights...",
         *       "no_material": false,
         *       "sources": [
         *         {
         *           "chunk_id": "3f1a9c2e-1234-4a5b-8c9d-abcdef123456",
         *           "document_id": "7c6b5a49-0000-1111-2222-abcdef123456",
         *           "filename": "unit1-introduction.pdf",
         *           "page_number": 4,
         *           "rank": 1,
         *           "snippet": "RAG combines retrieval with generation..."
         *         }
         *       ]
         *     }
         */
        ChatResponse: {
            /** Format: uuid */
            conversation_id: string;
            /** Format: uuid */
            message_id: string;
            answer: string;
            no_material: boolean;
            sources: components["schemas"]["Source"][];
            /**
             * @description Whether the sources were cited by the answer (`cited`: they are the chunks whose valid marker the answer contains) or are only the retrieved chunks because the answer holds no valid marker (`retrieved`). Null when there are no sources. It says nothing about whether a source supports a statement. Optional: clients that do not know it still receive the same `sources`.
             * @enum {string|null}
             */
            attribution?: "cited" | "retrieved" | null;
        };
        ActivityWindow: {
            /**
             * Format: date
             * @description Monday of the first week shown; the day after end when no week is shown
             */
            start: string;
            /**
             * Format: date
             * @description Sunday of the last week shown (never inside the open week)
             */
            end: string;
            /** @enum {string} */
            granularity: "week";
            /** @description Weeks shown; 0 when every week starts before the last unenrolment or has not ended */
            weeks: number;
        };
        ActivityPeriod: {
            /**
             * Format: date
             * @description Monday of the week
             */
            period_start: string;
            /** @description Questions of the week; null when fewer than the minimum group of students asked */
            count: number | null;
        };
        ActivityDocument: {
            /**
             * Format: uuid
             * @description Never null in this version, as deleted documents are not listed
             */
            document_id: string | null;
            filename: string;
            /** @description Answers that cite the document (not semantic support, not proof that the material was used); null below the minimum group of students */
            cited_appearances: number | null;
        };
        /** @enum {string} */
        TopicSource: "bookmarks" | "teacher";
        TopicEntry: {
            /** @description As sent; after collapsing spaces, 1 to 200 characters with at least one visible one */
            title: string;
            start_page: number;
            end_page: number;
        };
        DocumentTopicsUpdate: {
            revision: number;
            topics: components["schemas"]["TopicEntry"][];
        };
        TopicView: {
            title: string;
            start_page: number;
            end_page: number;
        };
        DocumentTopicsResponse: {
            /** Format: uuid */
            document_id: string;
            filename: string;
            editable: boolean;
            /** @enum {string|null} */
            reason: "not_ready" | "no_pages" | null;
            /** @description Highest page with text */
            last_page: number | null;
            revision: number;
            source: components["schemas"]["TopicSource"] | null;
            /** Format: date */
            counting_from: string | null;
            topics: components["schemas"]["TopicView"][];
        };
        RankedTopic: {
            /** Format: uuid */
            topic_id: string;
            title: string;
            /** Format: uuid */
            document_id: string;
            filename: string;
            start_page: number;
            end_page: number;
            /** Format: date */
            counted_since: string;
            /** @description Answers that cited the topic */
            answers: number;
            also_in: string[];
        };
        DocumentWithoutTopics: {
            /** Format: uuid */
            document_id: string;
            filename: string;
            /** @enum {string} */
            reason: "not_defined" | "no_pages";
        };
        RestartedDocument: {
            /** Format: uuid */
            document_id: string;
            filename: string;
            /** Format: date */
            counting_from: string;
        };
        TopicRankingResponse: {
            window: components["schemas"]["ActivityWindow"];
            minimum_group: number;
            topics_defined: number;
            topics: components["schemas"]["RankedTopic"][];
            documents_without_topics: components["schemas"]["DocumentWithoutTopics"][];
            restarted_documents: components["schemas"]["RestartedDocument"][];
        };
        SignalTopic: {
            /** Format: uuid */
            topic_id: string;
            title: string;
            /** Format: uuid */
            document_id: string;
            filename: string;
            start_page: number;
            end_page: number;
            /** Format: date */
            counted_since: string;
            /** @description Students with at least one question of the topic */
            students_asked: number;
            /** @description Of those, students who wrote at least once a phrase of the catalogue */
            students_with_signal: number;
        };
        LearningSignalsResponse: {
            window: components["schemas"]["ActivityWindow"];
            /** @description Fewest students on each side of a listed topic (5) */
            minimum_group: number;
            inheritance_gap_minutes: number;
            catalogue_version: string;
            topics_defined: number;
            topics: components["schemas"]["SignalTopic"][];
            documents_without_topics: components["schemas"]["DocumentWithoutTopics"][];
            restarted_documents: components["schemas"]["RestartedDocument"][];
        };
        ActivityResponse: {
            window: components["schemas"]["ActivityWindow"];
            /** @description Fewest distinct students behind a figure that is shown (5) */
            minimum_group: number;
            enrolled_students: number;
            /** @description Distinct students who asked in the window; null below the minimum group */
            active_students: number | null;
            questions: components["schemas"]["ActivityPeriod"][];
            /** @description Share of answers that stored no source; null below the minimum group */
            no_material_rate: number | null;
            /** @description Share of answers that cite none of their sources, including the answers with no material; null below the minimum group */
            no_cited_source_rate: number | null;
            documents: components["schemas"]["ActivityDocument"][];
            /** @description True when at least one figure is null */
            suppressed: boolean;
        };
        Conversation: {
            /** Format: uuid */
            id?: string;
            /** Format: uuid */
            subject_id?: string;
            /** Format: date-time */
            created_at?: string;
            /** @description Start of the conversation's first question, as one line of plain text (the name is historical: it is not the last message). Ends in an ellipsis when cut; null when there is nothing to show. */
            last_message_preview?: string | null;
        };
        Message: {
            /** Format: uuid */
            id?: string;
            /** @enum {string} */
            role?: "user" | "assistant";
            content?: string;
            /** Format: date-time */
            created_at?: string;
            sources?: components["schemas"]["Source"][];
            /**
             * @description Whether the sources were cited by the answer (`cited`: they are the chunks whose valid marker the answer contains) or are only the retrieved chunks because the answer holds no valid marker (`retrieved`). Null when there are no sources. It says nothing about whether a source supports a statement. Optional: clients that do not know it still receive the same `sources`.
             * @enum {string|null}
             */
            attribution?: "cited" | "retrieved" | null;
        };
    };
    responses: {
        /** @description Missing or invalid token */
        Unauthorized: {
            headers: {
                [name: string]: unknown;
            };
            content: {
                "application/json": components["schemas"]["Error"];
            };
        };
        /** @description Authenticated but not allowed (wrong role; for chat also not enrolled or consent missing) */
        Forbidden: {
            headers: {
                [name: string]: unknown;
            };
            content: {
                "application/json": components["schemas"]["Error"];
            };
        };
        /** @description Resource does not exist or is not visible to the caller (including another user's resources); the body is identical in both cases */
        NotFound: {
            headers: {
                [name: string]: unknown;
            };
            content: {
                "application/json": components["schemas"]["Error"];
            };
        };
        /** @description Resource already exists or state conflict */
        Conflict: {
            headers: {
                [name: string]: unknown;
            };
            content: {
                "application/json": components["schemas"]["Error"];
            };
        };
        /** @description Request validation failed */
        ValidationError: {
            headers: {
                [name: string]: unknown;
            };
            content: {
                "application/json": components["schemas"]["Error"];
            };
        };
        /**
         * @description Unexpected server error (code `INTERNAL_ERROR`, no details). When the cause is a write that the
         *     database refused at commit, the transaction was rolled back and nothing was stored or removed.
         *     An error raised after a successful commit is reported the same way, so a client that must be
         *     sure reads the resource before it repeats a request that is not idempotent.
         */
        InternalError: {
            headers: {
                [name: string]: unknown;
            };
            content: {
                "application/json": components["schemas"]["Error"];
            };
        };
        /**
         * @description The database could not be reached or the connection was lost (code `SERVICE_UNAVAILABLE`, no details,
         *     no connection data). When the connection was lost while the write was being committed, the outcome is
         *     uncertain: the change may or may not be stored, so read the resource before repeating the request
         *     (a creation that was in fact stored answers 409 when it is repeated).
         */
        ServiceUnavailable: {
            headers: {
                [name: string]: unknown;
            };
            content: {
                "application/json": components["schemas"]["Error"];
            };
        };
    };
    parameters: {
        SubjectId: string;
        ConversationId: string;
    };
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export type operations = Record<string, never>;
