
"""
EduPath: User-specific Supabase storage.

Each authenticated user has their own learning results.
"""

supabase_client = None
current_user_id = None


def configure_storage(client, user_id):
    """Connect storage to the currently authenticated user."""

    global supabase_client, current_user_id

    if client is None or not user_id:
        raise ValueError("Supabase client or user ID is missing.")

    supabase_client = client
    current_user_id = str(user_id)


def _check_storage():
    if supabase_client is None or current_user_id is None:
        raise RuntimeError("EduPath storage has not been configured.")


def _get_latest_record():
    _check_storage()

    response = (
        supabase_client
        .table("edupath_results")
        .select("id, results")
        .eq("user_id", current_user_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )

    records = response.data or []

    return records[0] if records else None


def save_results(results):
    """Save results only for the currently logged-in user."""

    _check_storage()

    record = _get_latest_record()

    if record:
        response = (
            supabase_client
            .table("edupath_results")
            .update({"results": results})
            .eq("id", record["id"])
            .eq("user_id", current_user_id)
            .execute()
        )
    else:
        response = (
            supabase_client
            .table("edupath_results")
            .insert({
                "user_id": current_user_id,
                "results": results
            })
            .execute()
        )

    return bool(response.data)


def load_results():
    """Load only the current user's saved results."""

    record = _get_latest_record()

    if not record:
        return None

    return record.get("results")


def results_exist():
    """Check whether the current user has saved results."""

    return _get_latest_record() is not None


def delete_results():
    """Delete only the current user's saved results."""

    _check_storage()

    response = (
        supabase_client
        .table("edupath_results")
        .delete()
        .eq("user_id", current_user_id)
        .execute()
    )

    return True
