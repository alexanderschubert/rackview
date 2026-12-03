<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use App\Models\User;
use App\Services\AccountSessions;
use App\Services\Workspace;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;
use Illuminate\Validation\Rule;

/**
 * Das eigene Konto: Name, E-Mail-Adresse und Passwort.
 */
class ProfileController extends Controller
{
    public function update(Request $request): JsonResponse
    {
        $user = $request->user();

        // Klein geschrieben speichern - PostgreSQL vergleicht sonst
        // Gross-/Kleinschreibung, und die Anmeldung wuerde scheitern.
        $request->merge(['email' => strtolower(trim((string) $request->input('email')))]);

        $daten = $request->validate([
            'name' => ['required', 'string', 'max:255'],
            'email' => ['required', 'string', 'email', 'max:255', Rule::unique('users', 'email')->ignore($user->id)],
        ], [
            'name.required' => __('rackview.common.name_required'),
            'name.max' => __('rackview.common.name_max'),
            'email.required' => __('rackview.common.email_required'),
            'email.email' => __('rackview.common.email_invalid'),
            'email.max' => __('rackview.common.email_max'),
            'email.unique' => __('rackview.common.email_taken_other'),
        ]);

        $user->update(['name' => trim($daten['name']), 'email' => $daten['email']]);

        return response()->json([
            'user' => $user->clientData(),
        ]);
    }

    /**
     * Eigenes Passwort aendern. Verlangt das bisherige Passwort, damit
     * niemand an einem kurz unbeaufsichtigten Rechner das Konto kapert.
     */
    public function password(Request $request): JsonResponse
    {
        $user = $request->user();

        $request->validate([
            'current_password' => ['required', 'string', 'current_password'],
            'password' => ['required', 'string', 'min:10', 'max:255', 'confirmed'],
        ], [
            'current_password.required' => __('rackview.account.current_required'),
            'current_password.current_password' => __('rackview.account.current_wrong'),
            'password.required' => __('rackview.account.new_required'),
            'password.min' => __('rackview.account.new_min'),
            'password.max' => __('rackview.account.new_max'),
            'password.confirmed' => __('rackview.account.new_mismatch'),
        ]);

        // Vor dem Abmelden merken, ob hier "Angemeldet bleiben" aktiv war
        $angemeldetBleiben = $request->hasCookie(Auth::guard('web')->getRecallerName());

        // Der Cast "hashed" im User-Modell verschluesselt das Passwort
        $user->update(['password' => $request->input('password')]);

        // Alle anderen Geraete abmelden; diese Sitzung bleibt bestehen.
        AccountSessions::end($user, $request->session()->getId());

        // Neu anmelden: neue Sitzungs-ID und - falls gewuenscht - ein
        // frisches "Angemeldet bleiben"-Cookie mit dem neuen Token.
        Auth::guard('web')->login($user, $angemeldetBleiben);

        return response()->json([
            'message' => __('rackview.account.password_changed'),
        ]);
    }

    /**
     * Passwort bestaetigen, bevor Konten verwaltet werden. Laravel merkt
     * sich den Zeitpunkt in der Sitzung; die Middleware "password.confirm"
     * verlangt danach drei Stunden lang keine erneute Eingabe.
     */
    public function confirmPassword(Request $request): JsonResponse
    {
        $request->validate([
            'password' => ['required', 'string', 'current_password'],
        ], [
            'password.required' => __('rackview.account.own_password_required'),
            'password.current_password' => __('rackview.account.own_password_wrong'),
        ]);

        $request->session()->passwordConfirmed();

        return response()->json(['message' => __('rackview.account.password_confirmed')]);
    }

    /**
     * Eigenes Konto samt Workspace loeschen: alle Racks, Geraete, Ports,
     * Verbindungen und Fotos. Verlangt das Passwort im selben Aufruf.
     */
    public function destroy(Request $request): JsonResponse
    {
        $user = $request->user();

        $request->validate([
            'password' => ['required', 'string', 'current_password'],
        ], [
            'password.required' => __('rackview.account.own_password_required'),
            'password.current_password' => __('rackview.account.own_password_wrong'),
        ]);

        // Ohne Admin liesse sich kein Konto mehr verwalten
        $andereAdmins = User::query()->where('is_admin', true)->whereKeyNot($user->id)->exists();
        $andereKonten = User::query()->whereKeyNot($user->id)->exists();

        if ($user->is_admin && $andereKonten && ! $andereAdmins) {
            return response()->json([
                'message' => __('rackview.account.only_admin'),
            ], 422);
        }

        Auth::guard('web')->logout();
        Workspace::deleteAccount($user);

        $request->session()->invalidate();
        $request->session()->regenerateToken();

        return response()->json(['message' => __('rackview.account.deleted')]);
    }
}
