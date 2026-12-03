<?php

namespace App\Console\Commands;

use App\Models\User;
use App\Services\AccountSessions;
use App\Services\TwoFactor;
use App\Services\Workspace;
use Illuminate\Console\Command;
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rules\Password;

/**
 * Legt ein Konto an oder setzt das Passwort eines bestehenden zurueck.
 *
 *   php artisan rackview:user admin@example.org --name="Alexander"
 *   php artisan rackview:user admin@example.org --admin
 *   php artisan rackview:user admin@example.org --disable-2fa
 *
 * Mit --admin wird das Konto (auch ein bestehendes) zum Admin - der Weg
 * zurueck, falls sich alle Admins ausgesperrt haben.
 *
 * Das Passwort wird verdeckt abgefragt und landet so weder in der
 * Shell-History noch in der Prozessliste.
 *
 * Die Ausgaben folgen der Sprache der Anwendung (APP_LOCALE, Standard de).
 */
class CreateUser extends Command
{
    protected $signature = 'rackview:user
        {email : Email address used to sign in}
        {--name= : Display name (only needed when creating)}
        {--admin : Make the account an admin}
        {--disable-2fa : Turn off two-factor sign-in (lost phone)}';

    protected $description = 'Create a RackView account or reset a password';

    public function handle(): int
    {
        $email = strtolower(trim($this->argument('email')));

        if (Validator::make(['email' => $email], ['email' => ['required', 'email']])->fails()) {
            $this->error(__('extra.cli.invalid_email'));
            return self::FAILURE;
        }

        $user = User::query()->where('email', $email)->first();

        return $user ? $this->bestehendesKonto($user) : $this->neuesKonto($email);
    }

    private function neuesKonto(string $email): int
    {
        $name = $this->option('name') ?: $this->ask(__('extra.cli.ask_name'));

        if (! trim((string) $name)) {
            $this->error(__('extra.cli.name_required'));
            return self::FAILURE;
        }

        $passwort = $this->passwortAbfragen();

        if ($passwort === null) {
            return self::FAILURE;
        }

        $neu = Workspace::createAccount($name, $email, $passwort, (bool) $this->option('admin'));
        $this->info(__('extra.cli.created', ['email' => $email]));

        if ($neu->is_admin) {
            $this->info(__('extra.cli.is_admin'));
        }

        return self::SUCCESS;
    }

    /**
     * Ohne Schalter wird das Passwort neu gesetzt. Mit --admin oder
     * --disable-2fa nur auf Nachfrage - das Handy kann weg sein, obwohl
     * das Passwort noch bekannt ist.
     */
    private function bestehendesKonto(User $user): int
    {
        $schalter = $this->option('admin') || $this->option('disable-2fa');

        $passwortNeu = ! $schalter || $this->confirm(__('extra.cli.reset_also'), false);
        $passwort = null;

        if ($passwortNeu) {
            $this->info(__('extra.cli.exists_reset', ['email' => $user->email]));
            $passwort = $this->passwortAbfragen();

            if ($passwort === null) {
                return self::FAILURE;
            }

            // Der Cast "hashed" im User-Modell verschluesselt das Passwort
            $user->password = $passwort;
        }

        if ($this->option('admin')) {
            $user->is_admin = true;
        }

        $user->save();

        if ($this->option('disable-2fa')) {
            TwoFactor::disable($user);
            $this->info(__('extra.cli.twofa_disabled'));
        }

        if ($passwortNeu) {
            // Wer das alte Passwort kannte, soll nicht angemeldet bleiben
            AccountSessions::end($user);
            $this->info(__('extra.cli.password_changed'));
        }

        if ($this->option('admin')) {
            $this->info(__('extra.cli.now_admin'));
        }

        return self::SUCCESS;
    }

    /** Passwort verdeckt abfragen; null bei Fehler (Meldung ist schon ausgegeben) */
    private function passwortAbfragen(): ?string
    {
        $passwort = $this->secret(__('extra.cli.new_password'));
        $wiederholung = $this->secret(__('extra.cli.repeat_password'));

        if ($passwort !== $wiederholung) {
            $this->error(__('extra.cli.mismatch'));
            return null;
        }

        $pruefung = Validator::make(['password' => $passwort], ['password' => ['required', Password::min(10)]]);

        if ($pruefung->fails()) {
            $this->error(__('extra.cli.too_short'));
            return null;
        }

        return $passwort;
    }
}
