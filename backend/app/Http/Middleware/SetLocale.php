<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/**
 * Antwortsprache pro Anfrage: Das Frontend schickt die gewaehlte Sprache im
 * Header X-Language. Fehlt er oder ist er unbekannt, gilt app.locale.
 */
class SetLocale
{
    public const SUPPORTED = ['en', 'de'];

    public function handle(Request $request, Closure $next): Response
    {
        $wunsch = strtolower(substr((string) $request->header('X-Language', ''), 0, 2));

        if (in_array($wunsch, self::SUPPORTED, true)) {
            app()->setLocale($wunsch);
        }

        return $next($request);
    }
}
