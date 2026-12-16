-- Keep scheduling dormant until the production route, data and Vault are verified.
do $migration$
declare
  job_id bigint;
begin
  job_id := cron.schedule('sync-flood-hourly', '2,40 * * * *', $job$
    select net.http_post(
      url := 'https://didung-air-quality.vercel.app/api/sync/flood',
      headers := jsonb_build_object('x-cron-secret',
        (select decrypted_secret from vault.decrypted_secrets where name='cron_secret')),
      body := '{}'::jsonb,
      timeout_milliseconds := 55000
    );
  $job$);
  perform cron.alter_job(job_id, active := false);
end;
$migration$;
