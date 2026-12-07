import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';
import { PanelConduccionInscripciones } from '../../components/PanelConduccionInscripciones';
import { legajoService } from '../../services/legajoService';

const cohorte = { nombre: 'Cohorte 2026', carrera: 'Maestría en Sistemas' };

const crearLegajo = (overrides = {}) => ({
  id: 'leg-1',
  numero_legajo: null,
  dni: '37111222',
  nombre: 'Lucia',
  apellido: 'Fernandez',
  estado: 'EN_REVISION',
  cohorte,
  ...overrides,
});

const renderConLegajos = async (items) => {
  vi.spyOn(legajoService, 'obtenerLegajos').mockResolvedValue({ items });
  render(<PanelConduccionInscripciones />);
  await waitFor(() => {
    expect(screen.getByText(`${items[0].nombre} ${items[0].apellido}`)).toBeDefined();
  });
};

describe('PanelConduccionInscripciones - acciones de coordinación', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  describe('Aprobación de legajo', () => {
    it('aprueba un legajo EN_REVISION tras confirmar en el modal y muestra el número oficial', async () => {
      await renderConLegajos([crearLegajo()]);
      vi.spyOn(legajoService, 'actualizarEstadoLegajo').mockResolvedValue({
        id: 'leg-1',
        estado: 'APROBADO',
        numero_legajo: '26-MISI-01-001',
      });

      fireEvent.click(screen.getByText('✓ Aprobar'));

      const modal = await screen.findByRole('dialog');
      expect(within(modal).getByText(/Confirmar Aprobación de Legajo/i)).toBeDefined();
      // El servicio no se invoca hasta que el coordinador confirma
      expect(legajoService.actualizarEstadoLegajo).not.toHaveBeenCalled();

      fireEvent.click(within(modal).getByText('✓ Confirmar Aprobación'));

      await waitFor(() => {
        expect(legajoService.actualizarEstadoLegajo).toHaveBeenCalledWith('leg-1', 'APROBADO');
      });
      await waitFor(() => {
        expect(screen.getByText(/N° de legajo: 26-MISI-01-001/)).toBeDefined();
      });
      expect(screen.queryByRole('dialog')).toBeNull();
      expect(screen.getByText('✓ Aprobado')).toBeDefined();
    });

    it('no aprueba el legajo si el coordinador cancela el modal', async () => {
      await renderConLegajos([crearLegajo()]);
      vi.spyOn(legajoService, 'actualizarEstadoLegajo').mockResolvedValue({});

      fireEvent.click(screen.getByText('✓ Aprobar'));
      const modal = await screen.findByRole('dialog');
      fireEvent.click(within(modal).getByText('Cancelar'));

      await waitFor(() => {
        expect(screen.queryByRole('dialog')).toBeNull();
      });
      expect(legajoService.actualizarEstadoLegajo).not.toHaveBeenCalled();
      expect(screen.getByText('✓ Aprobar')).toBeDefined();
    });

    it('informa el error del backend y mantiene el legajo sin aprobar', async () => {
      await renderConLegajos([crearLegajo()]);
      vi.spyOn(legajoService, 'actualizarEstadoLegajo').mockRejectedValue(
        new Error('Transición de estado no permitida')
      );

      fireEvent.click(screen.getByText('✓ Aprobar'));
      const modal = await screen.findByRole('dialog');
      fireEvent.click(within(modal).getByText('✓ Confirmar Aprobación'));

      await waitFor(() => {
        expect(
          screen.getByText(/Error al aprobar legajo: Transición de estado no permitida/)
        ).toBeDefined();
      });
      expect(screen.queryByText('✓ Aprobado')).toBeNull();
    });
  });

  describe('Observación de legajo', () => {
    it('observa un legajo con motivo y lo deja esperando subsanación', async () => {
      await renderConLegajos([crearLegajo()]);
      vi.spyOn(legajoService, 'actualizarEstadoLegajo').mockResolvedValue({
        id: 'leg-1',
        estado: 'OBSERVADO',
      });

      fireEvent.click(screen.getByText('⚠ Observar'));

      const textarea = await screen.findByLabelText(/Motivo de la observación/i);
      fireEvent.change(textarea, { target: { value: '  Falta el frente del DNI  ' } });
      fireEvent.click(screen.getByText('Guardar Observación'));

      // El motivo se envía sin espacios sobrantes
      await waitFor(() => {
        expect(legajoService.actualizarEstadoLegajo).toHaveBeenCalledWith(
          'leg-1',
          'OBSERVADO',
          'Falta el frente del DNI'
        );
      });
      await waitFor(() => {
        expect(screen.getByText('⚠ Esperando subsanación')).toBeDefined();
      });
      expect(screen.queryByRole('dialog')).toBeNull();
    });

    it('bloquea el guardado mientras el motivo esté vacío y no llama al backend', async () => {
      await renderConLegajos([crearLegajo()]);
      vi.spyOn(legajoService, 'actualizarEstadoLegajo').mockResolvedValue({});

      fireEvent.click(screen.getByText('⚠ Observar'));
      const textarea = await screen.findByLabelText(/Motivo de la observación/i);

      const btnGuardar = screen.getByText('Guardar Observación');
      expect(btnGuardar.disabled).toBe(true);

      // Solo espacios en blanco tampoco es un motivo válido
      fireEvent.change(textarea, { target: { value: '    ' } });
      expect(btnGuardar.disabled).toBe(true);

      // Forzar el submit del formulario muestra el error de validación
      fireEvent.submit(textarea.closest('form'));
      expect(await screen.findByText('El motivo de la observación es obligatorio.')).toBeDefined();
      expect(legajoService.actualizarEstadoLegajo).not.toHaveBeenCalled();
    });

    it('muestra el error del backend dentro del modal y conserva el legajo en revisión', async () => {
      await renderConLegajos([crearLegajo()]);
      vi.spyOn(legajoService, 'actualizarEstadoLegajo').mockRejectedValue(
        new Error('El legajo no admite observaciones')
      );

      fireEvent.click(screen.getByText('⚠ Observar'));
      const textarea = await screen.findByLabelText(/Motivo de la observación/i);
      fireEvent.change(textarea, { target: { value: 'Título ilegible' } });
      fireEvent.click(screen.getByText('Guardar Observación'));

      const alerta = await screen.findByRole('alert');
      expect(alerta.textContent).toContain('El legajo no admite observaciones');
      // El modal sigue abierto para que el coordinador pueda reintentar
      expect(screen.getByRole('dialog')).toBeDefined();
      expect(screen.queryByText('⚠ Esperando subsanación')).toBeNull();
    });
  });

  describe('Rechazo de legajo', () => {
    it('no permite confirmar el rechazo sin motivo y exige el mensaje de rechazo', async () => {
      await renderConLegajos([crearLegajo()]);
      vi.spyOn(legajoService, 'actualizarEstadoLegajo').mockResolvedValue({});

      fireEvent.click(screen.getByText('✕ Rechazar'));
      const textarea = await screen.findByLabelText(/Motivo del rechazo/i);

      expect(screen.getByText('Confirmar Rechazo').disabled).toBe(true);

      fireEvent.submit(textarea.closest('form'));
      expect(await screen.findByText('El motivo del rechazo es obligatorio.')).toBeDefined();
      expect(legajoService.actualizarEstadoLegajo).not.toHaveBeenCalled();
    });

    it('rechaza con motivo, actualiza el estado en la tabla y avisa con un toast', async () => {
      await renderConLegajos([crearLegajo()]);
      vi.spyOn(legajoService, 'actualizarEstadoLegajo').mockResolvedValue({
        id: 'leg-1',
        estado: 'RECHAZADO',
      });

      fireEvent.click(screen.getByText('✕ Rechazar'));
      const textarea = await screen.findByLabelText(/Motivo del rechazo/i);
      fireEvent.change(textarea, { target: { value: 'No acredita título de grado' } });
      fireEvent.click(screen.getByText('Confirmar Rechazo'));

      await waitFor(() => {
        expect(legajoService.actualizarEstadoLegajo).toHaveBeenCalledWith(
          'leg-1',
          'RECHAZADO',
          'No acredita título de grado'
        );
      });
      await waitFor(() => {
        expect(screen.getByText('✕ Rechazado')).toBeDefined();
      });
      expect(screen.getByText(/Preinscripción de Lucia Fernandez rechazada correctamente/)).toBeDefined();
    });

    it('cancelar el modal de rechazo no modifica el legajo', async () => {
      await renderConLegajos([crearLegajo()]);
      vi.spyOn(legajoService, 'actualizarEstadoLegajo').mockResolvedValue({});

      fireEvent.click(screen.getByText('✕ Rechazar'));
      const modal = await screen.findByRole('dialog');
      fireEvent.click(within(modal).getByText('Cancelar'));

      await waitFor(() => {
        expect(screen.queryByRole('dialog')).toBeNull();
      });
      expect(legajoService.actualizarEstadoLegajo).not.toHaveBeenCalled();
      expect(screen.getByText('✕ Rechazar')).toBeDefined();
    });
  });

  describe('Inicio de revisión y acciones disponibles según estado', () => {
    it('pasa un legajo ENVIADO a EN_REVISION y habilita las acciones de dictamen', async () => {
      await renderConLegajos([crearLegajo({ estado: 'ENVIADO' })]);
      vi.spyOn(legajoService, 'actualizarEstadoLegajo').mockResolvedValue({
        id: 'leg-1',
        estado: 'EN_REVISION',
      });

      // En ENVIADO todavía no se puede dictaminar
      expect(screen.queryByText('✓ Aprobar')).toBeNull();
      fireEvent.click(screen.getByText(/Iniciar Revisión/));

      await waitFor(() => {
        expect(screen.getByText('✓ Aprobar')).toBeDefined();
      });
      expect(screen.getByText('⚠ Observar')).toBeDefined();
      expect(screen.getByText('✕ Rechazar')).toBeDefined();
      expect(screen.getByText(/pasado a En Revisión/)).toBeDefined();
    });

    it('informa el error si no se puede iniciar la revisión y mantiene el estado', async () => {
      await renderConLegajos([crearLegajo({ estado: 'ENVIADO' })]);
      vi.spyOn(legajoService, 'actualizarEstadoLegajo').mockRejectedValue(
        new Error('Servicio no disponible')
      );

      fireEvent.click(screen.getByText(/Iniciar Revisión/));

      await waitFor(() => {
        expect(
          screen.getByText(/Error al iniciar revisión del legajo: Servicio no disponible/)
        ).toBeDefined();
      });
      expect(screen.getByText(/Iniciar Revisión/)).toBeDefined();
      expect(screen.queryByText('✓ Aprobar')).toBeNull();
    });

    it.each([
      ['BORRADOR', 'En borrador'],
      ['OBSERVADO', '⚠ Esperando subsanación'],
      ['APROBADO', '✓ Aprobado'],
      ['RECHAZADO', '✕ Rechazado'],
    ])('no ofrece acciones de dictamen para un legajo en estado %s', async (estado, etiqueta) => {
      await renderConLegajos([crearLegajo({ estado })]);

      expect(screen.getByText(etiqueta)).toBeDefined();
      expect(screen.queryByText('✓ Aprobar')).toBeNull();
      expect(screen.queryByText('⚠ Observar')).toBeNull();
      expect(screen.queryByText('✕ Rechazar')).toBeNull();
      expect(screen.queryByText(/Iniciar Revisión/)).toBeNull();
    });

    it('permite abrir la auditoría de documentos en cualquier estado', async () => {
      await renderConLegajos([
        crearLegajo({ id: 'leg-a', nombre: 'Ana', apellido: 'Lopez', estado: 'APROBADO' }),
        crearLegajo({ id: 'leg-b', nombre: 'Beto', apellido: 'Ruiz', estado: 'RECHAZADO' }),
      ]);

      expect(screen.getAllByText('📄 Docs')).toHaveLength(2);
    });
  });

  describe('Auditoría documental (PDFs del legajo)', () => {
    const documentos = [
      {
        id: 'doc-1',
        tipo: 'DNI',
        nombre_original: 'dni.pdf',
        tamanio_bytes: 2048,
        fecha_subida: '2026-03-01T10:00:00Z',
      },
      {
        id: 'doc-2',
        tipo: 'FORM_BECA',
        nombre_original: 'beca.pdf',
        tamanio_bytes: 4096,
        fecha_subida: '2026-03-01T10:05:00Z',
      },
    ];

    const abrirAuditoria = async (docs = documentos) => {
      await renderConLegajos([crearLegajo()]);
      vi.spyOn(legajoService, 'obtenerDocumentosLegajo').mockResolvedValue(docs);
      fireEvent.click(screen.getByText('📄 Docs'));
      return screen.findByRole('dialog');
    };

    it('lista los documentos del legajo con su tipo legible, incluido FORM_BECA', async () => {
      const modal = await abrirAuditoria();

      expect(legajoService.obtenerDocumentosLegajo).toHaveBeenCalledWith('leg-1');
      expect(await within(modal).findByText('dni.pdf')).toBeDefined();
      expect(within(modal).getByText('Documento de Identidad (DNI)')).toBeDefined();
      expect(within(modal).getByText('Formulario de Beca')).toBeDefined();
      expect(within(modal).getByText('beca.pdf')).toBeDefined();
    });

    it('descarga el PDF seleccionado con su nombre original', async () => {
      const modal = await abrirAuditoria();
      vi.spyOn(legajoService, 'descargarDocumento').mockResolvedValue(undefined);

      await within(modal).findByText('dni.pdf');
      fireEvent.click(within(modal).getAllByText('⬇ Bajar')[0]);

      await waitFor(() => {
        expect(legajoService.descargarDocumento).toHaveBeenCalledWith('doc-1', 'dni.pdf');
      });
    });

    it('abre el visor del PDF en una pestaña nueva sin exponer el opener', async () => {
      const modal = await abrirAuditoria();
      vi.spyOn(legajoService, 'obtenerUrlVisorDocumento').mockResolvedValue('blob:http://localhost/doc-2');
      const abrir = vi.spyOn(window, 'open').mockImplementation(() => null);

      await within(modal).findByText('beca.pdf');
      fireEvent.click(within(modal).getAllByText('👁 Ver')[1]);

      await waitFor(() => {
        expect(legajoService.obtenerUrlVisorDocumento).toHaveBeenCalledWith('doc-2');
      });
      expect(abrir).toHaveBeenCalledWith('blob:http://localhost/doc-2', '_blank', 'noopener,noreferrer');
    });

    it('avisa con un toast si falla la descarga del archivo', async () => {
      const modal = await abrirAuditoria();
      vi.spyOn(legajoService, 'descargarDocumento').mockRejectedValue(new Error('Archivo no encontrado'));

      await within(modal).findByText('dni.pdf');
      fireEvent.click(within(modal).getAllByText('⬇ Bajar')[0]);

      await waitFor(() => {
        expect(screen.getByText(/Error al descargar el archivo: Archivo no encontrado/)).toBeDefined();
      });
    });

    it('muestra un mensaje cuando el aspirante no subió documentos', async () => {
      const modal = await abrirAuditoria([]);

      expect(await within(modal).findByText(/aún no tiene archivos PDF adjuntos/i)).toBeDefined();
    });

    it('muestra el error si no se pueden obtener los documentos y permite cerrar el modal', async () => {
      await renderConLegajos([crearLegajo()]);
      vi.spyOn(legajoService, 'obtenerDocumentosLegajo').mockRejectedValue(new Error('Sin permisos'));

      fireEvent.click(screen.getByText('📄 Docs'));

      const alerta = await screen.findByRole('alert');
      expect(alerta.textContent).toContain('Sin permisos');

      fireEvent.click(screen.getByLabelText('Cerrar modal'));
      await waitFor(() => {
        expect(screen.queryByRole('dialog')).toBeNull();
      });
    });
  });
});
