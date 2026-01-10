# Supabase Setup for Janus Labs

## Prerequisites

- Supabase account (free tier works)
- Railway account with janus-labs-web project

## Setup Steps

### 1. Create Supabase Project

1. Go to [supabase.com](https://supabase.com) and sign in
2. Click "New Project"
3. Choose your organization
4. Enter project name: `janus-labs`
5. Set a strong database password (save this!)
6. Choose region closest to your Railway deployment
7. Click "Create new project"

### 2. Run Schema SQL

1. In Supabase dashboard, go to **SQL Editor**
2. Create a new query
3. Copy contents of `schema.sql` and paste
4. Click "Run" - should see "Success"

### 3. Run Views SQL

1. In SQL Editor, create another new query
2. Copy contents of `views.sql` and paste
3. Click "Run" - should see "Success"

### 4. Get API Credentials

1. Go to **Settings** → **API** in the left sidebar
2. Copy the following values:
   - **Project URL** (looks like `https://xxxxx.supabase.co`)
   - **service_role key** (NOT anon key - this is the secret admin key)

### 5. Configure Railway

Add these environment variables to your Railway project:

| Variable | Value |
|----------|-------|
| `SUPABASE_URL` | Your Project URL |
| `SUPABASE_SERVICE_KEY` | Your service_role key |
| `JANUS_HMAC_SECRET` | Generate with: `openssl rand -hex 32` |

### 6. Verify Setup

Test the API connectivity:

```bash
# Replace with your values
curl "https://YOUR_PROJECT.supabase.co/rest/v1/submissions?select=*&limit=1" \
  -H "apikey: YOUR_ANON_KEY" \
  -H "Authorization: Bearer YOUR_ANON_KEY"
```

Should return `[]` (empty array) if schema is correct.

## Troubleshooting

### "relation 'submissions' does not exist"
Run `schema.sql` again in SQL Editor.

### "permission denied for table submissions"
Check RLS policies are created. The INSERT policy requires `service_role`.

### Percentile always shows 100%
Check that `views.sql` was run successfully. Query `leaderboard_view` directly to verify.

## Security Notes

- **NEVER** expose `service_role` key in client-side code
- The FastAPI backend uses `service_role` to insert submissions
- CLI users don't need any Supabase credentials
- RLS prevents direct inserts with anon key
